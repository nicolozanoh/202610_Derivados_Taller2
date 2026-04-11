import pandas as pd
import numpy as np
from pathlib import  Path
from  datetime import timedelta, date, datetime
from dateutil.relativedelta import relativedelta
from scipy.stats import norm
import matplotlib.pyplot as plt

##### CONFIGURACIÓN INICIAL #####

ruta = Path(__file__).resolve().parents[1]

data = ruta / "data"

raw = data / "raw"

colcap  = pd.read_excel(raw / "COLCAP.xlsx")

colcap["Date"] = pd.to_datetime(colcap["Date"])

colcap = colcap.dropna()

##### DECLARACIÓN VARIABLES #####

s_0 = 2300
r = 0.1025
T = 1
k     = 2400
T      = 1.0
j     = 52
dt     = T / j 

##### PUNTO A: CALCULO DE SIGMA #####

ultima_fecha = pd.to_datetime(date(2026, 3, 27))

fecha_ini = ultima_fecha - relativedelta(years=2)

colcap = colcap[(colcap["Date"] >= fecha_ini) & (colcap["Date"]<=ultima_fecha)]

colcap["log_return"] = np.log(colcap["Close"] / colcap["Close"].shift(1))

sigma = colcap["log_return"].std()

sigma = sigma * ((250)**(0.5))

print(f"VOLATILIDAD: {sigma}")

##### PUNTO B: VALORACION CALL EUROPEA #####

k = 2400

precios_iniciales = [i for i in range(1000, 3001)]

def bsm_call(s, k, r, sigma, T):
    if T <= 0:
        return np.maximum(s - k, 0.0)
    
    d1 = (np.log(s/k)+(r+0.5*sigma**2)*T) / (sigma * (T**(1/2)))
    d2 = d1 - sigma * (T ** (1/2))
    precio = s * norm.cdf(d1) - k * np.exp(-r * T) * norm.cdf(d2)
    return precio

precios = []

for precio in precios_iniciales:
    precios.append(bsm_call(precio, k, r, sigma, 1))

plt.plot(precios_iniciales, precios)

c_bsm = bsm_call(s_0,k,r,sigma,T)

print(f"Precio BSM: {c_bsm:.4f}")

##### PUNTO C: SIMULACIONES MONTE CARLO #####

def simulate_paths(M, j, dt, s_0, r, sigma, seed):
    rng = np.random.default_rng(seed)
    Z = rng.normal(0, np.sqrt(dt), size=(M, j))
    log_incr = (r - 0.5*sigma**2)*dt + sigma*Z
    log_S = np.log(s_0) + np.cumsum(log_incr, axis=1)
    S = np.concatenate([np.full((M,1), s_0), np.exp(log_S)], axis=1)
    return S

Ms = [2000, 1000, 500, 250]
std_errors = {}

for m_idx, M in enumerate(Ms):
    errs = np.empty(10)
    for it in range(10):
        S = simulate_paths(M, j, dt, s_0, r, sigma, seed=24+it+1000*m_idx)
        payoff = np.maximum(S[:, -1] - k, 0.0)
        C_MC = np.exp(-r*T) * payoff.mean()
        errs[it] = C_MC - c_bsm
    std_errors[M] = errs.std(ddof=1)
    print(f"M={M:5d}  std(error)={std_errors[M]:.4f}")

##### PUNTO D: VALORACIÓN OPCIONES CON SIMULACIONES #####

M = 2000
S = simulate_paths(M, j, dt, s_0, r, sigma, seed=123)

P_avg = S[:, 1:].mean(axis=1)
V_asiatica = np.exp(-r*T) * np.maximum(P_avg - k, 0.0).mean()

L = 2300
activated = S[:, 1:].min(axis=1) < L
payoff_di = np.maximum(S[:, -1] - k, 0.0) * activated
V_di = np.exp(-r*T) * payoff_di.mean()

print(f"Asiática   : {V_asiatica:.4f}")
print(f"Down-and-In: {V_di:.4f}")

##### PUNTO E: DELTA COBERTURA Y REBALANCEO #####

def bsm_delta(S, k, r, sigma, tau):
    if tau <= 0:
        return (S > k).astype(float)
    d1 = (np.log(S/k) + (r + 0.5*sigma**2)*tau) / (sigma*np.sqrt(tau))
    return norm.cdf(d1)

N_units = 1_000_000
N_sims  = 100
pygs = np.empty((2, N_sims))

t_grid = np.arange(j+1) * dt
tau    = T - t_grid

for it in range(N_sims):
    rng = np.random.default_rng(240+it)
    Z = rng.normal(0, np.sqrt(dt), size=j)
    log_incr = (r - 0.5*sigma**2)*dt + sigma*Z
    S_path = np.concatenate([[s_0], s_0*np.exp(np.cumsum(log_incr))])

    BSM_t   = np.empty(j+1)
    delta_t = np.empty(j+1)
    for i in range(j):
        BSM_t[i]   = bsm_call(S_path[i], k, r, sigma, tau[i])
        delta_t[i] = bsm_delta(S_path[i], k, r, sigma, tau[i])
    BSM_t[-1]   = max(S_path[-1] - k, 0.0)
    delta_t[-1] = float(S_path[-1] > k)

    cash = np.empty(j+1)
    cash[0] = BSM_t[0]*N_units - delta_t[0]*S_path[0]*N_units
    for i in range(1, j):
        cash[i] = cash[i-1]*np.exp(r*dt) - (delta_t[i] - delta_t[i-1])*S_path[i]*N_units
    cash[-1] = (cash[-2]*np.exp(r*dt)
                + delta_t[-2]*S_path[-1]*N_units      
                - max(S_path[-1] - k, 0.0)*N_units)   
    PyG_lux = cash[-1]

    # ---- DUMB (vendedor sin hedge) ----
    cash_d = BSM_t[0]*N_units * np.exp(r*T) - max(S_path[-1] - k, 0.0)*N_units
    PyG_dum = cash_d

    pygs[0, it] = PyG_lux
    pygs[1, it] = PyG_dum

print(f"LUXOR: media={pygs[0].mean():.2f}  std={pygs[0].std(ddof=1):.2f}")
print(f"DUMB : media={pygs[1].mean():.2f}  std={pygs[1].std(ddof=1):.2f}")

# Histograma
edges = np.linspace(pygs.min(), pygs.max(), 40)
plt.figure(figsize=(9,5))
plt.hist(pygs[0], bins=edges, color=(0, 0.447, 0.741),
         alpha=0.6, label="LUXOR (delta-hedge)")
plt.hist(pygs[1], bins=edges, color=(0.85, 0.325, 0.098),
         alpha=0.6, label="DUMB (sin cobertura)")
plt.xlabel("PyG final"); plt.ylabel("Frecuencia")
plt.title("Distribución del PyG final")
plt.legend(); plt.grid(True); plt.tight_layout()
plt.show()