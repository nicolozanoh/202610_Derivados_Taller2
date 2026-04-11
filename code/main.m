%Taller derivados financieros #2
clc;
clear all;
er_BSM = NaN(10,1);
for iter = 1:10
rng(24+iter)
%colcap = readtable("COLCAP.xlsx");
r = 0.1025;
sigma = 0.16534158430757182;
strike = 2400;
M=2000;
T = NaN(1,53);
T(1,1) = 0;
for i = 2:53
    T(1,i) = 1/52+T(1,i-1);
end
C_BSM = 2300*normcdf(((log(2300/strike)+(1-T(1,1))*(r+(sigma^2)/2))/(sigma*((1-T(1,1))^(1/2)))),0,1)-exp(-r*(1-T(1,1)))*strike*normcdf(((log(2300/strike)+(1-T(1,1))*(r-(sigma^2)/2))/(sigma*((1-T(1,1))^(1/2)))),0,1);
Z = NaN(M,52);
Z = normrnd(0,(1/52)^(1/2),M,52);
S0 = NaN(M,53);
S0(:,1) = 2300;
for i = 1:M
    for j = 2:53
S0(i,j) = S0(i,j-1)*exp((r-(1/2)*((sigma)^2))*(1/52)+sigma*(Z(i,j-1)));
    end
end
C = NaN(M,1);
for i = 1:M
if S0(i,53) <strike
C(i,1) = 0;
else
C(i,1) = exp(-r)*(S0(i,53)-strike);
end
end
VO  = mean(C);
er_BSM(iter,1) = VO-C_BSM;
end
media_error = mean(er_BSM);
std_error = std(er_BSM);
%% Punto d valoración de opciones
%Opción asiatica:
M=2000;
Z = normrnd(0,(1/52)^(1/2),M,52);
S0 = NaN(M,53);
S0(:,1) = 2300;
for i = 1:M
    for j = 2:53
S0(i,j) = S0(i,j-1)*exp((r-(1/2)*((sigma)^2))*(1/52)+sigma*(Z(i,j-1)));
    end
end
C = NaN(M,1);
for i = 1:M
if mean(S0(i,2:53)) <strike
C(i,1) = 0;
else
C(i,1) = exp(-r)*(mean(S0(i,2:53))-strike);
end
end
Vasiatica = mean(C);
stdasiatica = std(C);
%down and in:
C = NaN(M,1);
for i = 1:M
if (S0(i,53) <strike || min(S0(i,2:53))>=2300)
C(i,1) = 0;
else
C(i,1) = exp(-r)*(S0(i,53)-strike);
end
end
Vdi = mean(C);
stddi = std(C);
%% LUXOR
%pygs
%fila 1 luxor, fila 2 dumb
pygs = NaN(2,100);
for iter = 1:100
rng(240+iter)
camino = NaN(1,53);
Z = normrnd(0,(1/52)^(1/2),1,52);
camino(1,1) = 2300;
for i = 2:53
    camino(1,i) = camino(1,i-1)*exp((r-(1/2)*((sigma)^2))*(1/52)+sigma*(Z(1,i-1)));
end
%valorar BSM
delta = NaN(1,53);
for i = 1:52
delta(1,i) = normcdf(((log(camino(1,i)/strike)+(1-T(1,i))*(r+(sigma^2)/2))/(sigma*((1-T(1,i))^(1/2)))),0,1);
end
if camino(1,53) > strike
    delta(1,53) =1;
else
    delta(1,53)=0;
end
%portafolio LUXOR
lux= NaN(2,53);
lux(2,1) = 1000000*C_BSM(1,1)-delta(1,1)*camino(1,1)*1000000;
%cuenta de ahorros
for i = 2:52
    lux(2,i) = lux(2,i-1)*exp(r*(1/52))-camino(1,i)*(delta(1,i)-delta(1,i-1))*1000000;
end
if camino(1,53) > strike
lux(2,53)= lux(2,52)*exp(r*(1/52))-camino(1,53)*(delta(1,53)-delta(1,52))*1000000+1000000*camino(1,53)-1000000*(camino(1,53)-strike);
else
    lux(2,53)= lux(2,52)*exp(r*(1/52))-camino(1,53)*(delta(1,53)-delta(1,52))*1000000;
end
%dumb
dum =NaN(2,53);
dum(2,1) = 1000000*C_BSM(1,1);
%cuenta de ahorros
for i = 2:52
    dum(2,i) = dum(2,i-1)*exp(r*(1/52));
end
if camino(1,53) > strike
dum(2,53)= dum(2,52)*exp(r*(1/52))-1000000*(camino(1,53)-strike);
else
    dum(2,53)= dum(2,52)*exp(r*(1/52));
end
pygs(1,iter)=lux(2,53);
pygs(2,iter) =dum(2,53);
end
edges = linspace(min(pygs(:)), max(pygs(:)), 100); % common bins
figure;
hold on;
set(gcf,'Color','w');
h1 = histogram(pygs(1,:), edges, 'FaceColor', [0 0.4470 0.7410], 'EdgeColor', 'none', 'FaceAlpha', 0.5);
h2 = histogram(pygs(2,:),edges, 'FaceColor', [0.8500 0.3250 0.0980], 'EdgeColor', 'none', 'FaceAlpha', 0.5);
xlabel('PyG');
ylabel(['Frecuencia']);
legend({'LUXOR (cubierto en delta)','DUMB'}, 'Location', 'north');
title('P&G de los portafolios');
hold off;