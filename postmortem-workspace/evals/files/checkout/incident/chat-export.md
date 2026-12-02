# Export do canal #inc-checkout, 2026-11-18 (horários em UTC)

[14:07] alertmanager: CheckoutErrorRateHigh: taxa de erro do checkout acima de 5% por 5 min. Página enviada para o plantão de SRE (marina).
[14:09] marina: ack, tô de plantão, olhando
[14:12] marina: painel da payments-api: p99 em 8s. CPU do banco normal, sem lock aparente.
[14:15] bia: suporte aqui. clientes reclamando de "pagamento não concluído". 37 tickets até agora.
[14:18] marina: p99 não cede. vou reiniciar os pods da payments-api, parece conexão presa.
[14:20] marina: pods reiniciados.
[14:26] marina: não melhorou. taxa de erro continua em ~40%.
[14:31] rafael: cheguei (time de pagamentos). no log da payments-api tá cheio de "connection pool exhausted".
[14:33] rafael: isso bate com o meu PR de hoje cedo, o #2291, que baixou o pool de 50 pra 10. passou no teste de carga em staging, mas staging tem 1/10 do tráfego de produção.
[14:36] marina: o deploy das 13:58 foi esse?
[14:37] rafael: foi, v412.
[14:38] marina: vamos de rollback pra v411.
[14:41] deploy-bot: rollback concluído: payments-api v411 em produção.
[14:52] alertmanager: CheckoutErrorRateHigh resolvido.
[14:55] bia: os tickets pararam de chegar. fechamos em 112.
[14:58] marina: alguém sabe quantos pedidos falharam no total?
[15:01] rafael: ainda não. o time de dados vai levantar.
[15:04] rafael: vou abrir um ticket pra gente ter teste de carga com volume de produção antes de mexer em pool de conexão.
[15:06] marina: fechou. postmortem fica pra amanhã.
