# Fluxo de checkout

Este documento descreve o que acontece quando o cliente finaliza a compra no app.

```mermaid
sequenceDiagram
    autonumber
    actor C as Cliente
    participant APP as App
    participant PED as API de Pedidos
    participant PAG as Gateway de Pagamento
    participant FILA as Fila de Pedidos

    C->>APP: Toca em "Finalizar compra"
    APP->>+PED: POST /v1/pedidos
    Note over APP,PED: Body: { "carrinho_id": "...", "cartao_token": "..." }
    PED->>+PAG: POST /cobrancas
    PAG-->>-PED: 201 Created
    Note over PAG,PED: { "cobranca_id": "...", "status": "aprovada" }
    PED-)FILA: pedido.confirmado
    PED-->>-APP: 201 Created
    APP-->>C: Mostra a confirmação
```

## Como ler

- No passo 2 o app envia o carrinho e o token do cartão; o número do cartão nunca passa pela API de Pedidos.
- A cobrança (passos 3 e 4) é síncrona: a API de Pedidos espera a resposta do gateway antes de seguir.
- O passo 5 é assíncrono: a API publica o evento e não espera os consumidores.
- O cliente só vê a confirmação no passo 7, depois que a API responde no passo 6.

## Pendências

- O time de antifraude vai consumir `pedido.confirmado` (passo 5) a partir do próximo trimestre.
