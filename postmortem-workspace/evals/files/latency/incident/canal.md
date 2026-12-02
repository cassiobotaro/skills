# Export do canal #inc-api, 2026-11-21 (sábado, horários em UTC)

[02:14] alertmanager: ApiLatencyHigh: p99 da API pública acima de 2s por 5 min. Página enviada para o plantão (diego).
[02:17] diego: ack. plantão de plataforma aqui. p99 em 4,5s, taxa de erro normal.
[02:21] diego: nenhum deploy desde quinta. CPU dos pods em 30%.
[02:25] diego: disco do host do banco com iowait alto, 60%.
[02:29] diego: pode ter sido o backup noturno, ele roda às 02:00. mas ele roda toda noite e nunca deu isso.
[02:35] alertmanager: ApiLatencyHigh resolvido.
[02:37] diego: voltou sozinho. p99 em 300ms. não mexi em nada.
[09:10] lucia: bom dia, DBA aqui. vi o canal. o backup de ontem terminou às 02:31, uns 20 min a mais que o normal. não sei por quê ainda.
[09:14] diego: outra hipótese: vizinho barulhento no host, a gente divide o storage com o time de analytics.
[09:20] lucia: segunda eu olho os logs do backup e o uso do storage pelo analytics.
[09:22] diego: nenhum cliente reclamou, o suporte não tem ticket.
