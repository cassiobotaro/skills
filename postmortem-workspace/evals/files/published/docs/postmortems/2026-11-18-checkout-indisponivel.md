# Postmortem: erros no checkout em 2026-11-18

Status: Publicado em 2026-11-20

## Resumo

Em 18 de novembro de 2026, entre 14:02 e 14:52 UTC, o checkout devolveu erro em parte dos
pagamentos. O gatilho foi o deploy da payments-api v412, que reduziu o pool de conexões do
banco de 50 para 10. O plantão de SRE voltou a versão v411 às 14:41.

## Impacto

O suporte recebeu 112 tickets de clientes com "pagamento não concluído". O número de pedidos
que falharam ainda não é conhecido; o time de dados está levantando.

## Linha do tempo (UTC)

- 13:58 O pipeline publica a payments-api v412 em produção (deploys.log).
- 14:02 A taxa de erro do checkout passa de 5% (alerts.log).
- 14:07 O alerta CheckoutErrorRateHigh dispara e aciona o plantão de SRE (alerts.log).
- 14:20 O plantão reinicia os pods da payments-api; a taxa de erro não muda (canal #inc-checkout).
- 14:31 Um desenvolvedor do time de pagamentos encontra "connection pool exhausted" no log (canal #inc-checkout).
- 14:41 O plantão volta a payments-api para a v411 (deploys.log).
- 14:52 O alerta é resolvido (alerts.log).

## O que aconteceu

O PR #2291 reduziu o pool porque o banco de pagamentos tinha chegado perto do limite de
conexões na semana anterior. O teste de carga passou em staging, que recebe um décimo do
tráfego de produção.

## Ações

- Teste de carga com volume de produção antes de mudar o pool de conexões (time de pagamentos, sem prazo definido).
