# Diagnóstico de rede

Quando alguém diz "estou sem internet", o problema pode estar em vários lugares: no computador, no roteador, na operadora ou no DNS. Este programa testa um por vez, na ordem certa, para na primeira falha, explica a causa em português simples e escreve o chamado pronto.

![Relatório com um exemplo de falha de DNS](imagem.png)

*Imagem de um exemplo simulado.*

## O que ele testa

| Ordem | Teste | Se falhar, a causa provável é |
| --- | --- | --- |
| 1 | O computador recebeu um IP? | DHCP, cabo ou Wi-Fi |
| 2 | O roteador responde? | Rede local |
| 3 | Há saída para a internet? | Modem ou operadora |
| 4 | O DNS traduz nomes? | Servidor DNS |
| 5 | O site abre? | Site, proxy ou firewall |

## Como usar

Precisa só do Python 3.8 ou mais novo. Não instala nada.

```
python diagnostico.py
```

Para ver um exemplo de falha sem estragar a sua rede:

```
python diagnostico.py --simular dns
```

As opções são `ip`, `gateway`, `internet`, `dns` e `site`.

O programa cria dois arquivos na pasta: `relatorio.html`, para abrir no navegador, e `chamado.txt`, para colar no sistema de chamados. Nenhum deles mostra o endereço IP da máquina.

## Testes

```
python -m unittest testes.py
```

## Limites

- Ele aponta a causa provável. Quem confirma é o técnico.
- Redes que bloqueiam ping podem gerar um alerta falso na etapa 3.
- Os testes usam o servidor 8.8.8.8 e o site do Google.

## Sobre

Projeto de estudo de Eliezer Rodrigues, feito com apoio de IA (Claude) na escrita do código.
