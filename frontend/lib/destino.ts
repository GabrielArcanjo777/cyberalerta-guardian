const TELAS = new Set(['/painel', '/whatsapp', '/mfa'])

/** Para onde ir depois do login. Só telas daqui: um link malicioso não leva para outro site. */
export function destinoSeguro(pedido: string | null): string {
  return pedido && TELAS.has(pedido) ? pedido : '/painel'
}
