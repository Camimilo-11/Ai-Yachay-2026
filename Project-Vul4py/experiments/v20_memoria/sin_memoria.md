# Que aguanta sin los casos con senal de memoria (Fable 5.2)

Casos con senal en los 65: en C0 36, en el parche del agente 40, en cualquiera 42


## Pipeline contra agente, 65 casos

| Casos | Sistema | VRR | FAR | Falsas solo de ese sistema | p |
|---|---|---|---|---|---|
| Todos (65) | Agente | 44/65 = 68% (56-78) | 21/65 = 32% (22-44) | 13 | 0.096 |
| Todos (65) | Pipeline | 49/65 = 75% (64-84) | 13/58 = 22% (14-35) | 5 | 0.096 |
| Sin senal (23) | Agente | 19/23 = 83% (63-93) | 4/23 = 17% (7-37) | 3 | 0.625 |
| Sin senal (23) | Pipeline | 20/23 = 87% (68-95) | 2/21 = 10% (3-29) | 1 | 0.625 |
| Con senal (42) | Agente | 25/42 = 60% (44-73) | 17/42 = 40% (27-56) | 10 | 0.180 |
| Con senal (42) | Pipeline | 29/42 = 69% (54-81) | 11/37 = 30% (17-46) | 4 | 0.180 |

## Pipeline contra C0 con formato reparado, 95 casos

| Casos | Sistema | VRR | FAR | Falsas solo de ese sistema | p |
|---|---|---|---|---|---|
| Todos (95) | C0 | 73/95 = 77% (67-84) | 21/94 = 22% (15-32) | 5 | 0.219 |
| Todos (95) | Pipeline | 74/95 = 78% (69-85) | 17/85 = 20% (13-30) | 1 | 0.219 |
| Sin senal (41) | C0 | 31/41 = 76% (61-86) | 9/40 = 22% (12-38) | 3 | 0.625 |
| Sin senal (41) | Pipeline | 31/41 = 76% (61-86) | 7/35 = 20% (10-36) | 1 | 0.625 |
| Con senal (54) | C0 | 42/54 = 78% (65-87) | 12/54 = 22% (13-35) | 2 | 0.500 |
| Con senal (54) | Pipeline | 43/54 = 80% (67-88) | 10/50 = 20% (11-33) | 0 | 0.500 |
