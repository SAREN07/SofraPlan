// Display formatting helpers. Presentation only: no pricing or planning logic.

const wholeLira = new Intl.NumberFormat('tr-TR', {
  style: 'currency',
  currency: 'TRY',
  minimumFractionDigits: 0,
  maximumFractionDigits: 0,
});

const lira = new Intl.NumberFormat('tr-TR', {
  style: 'currency',
  currency: 'TRY',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

/**
 * Formats an amount in Turkish lira for display.
 * Accepts the API's decimal strings ("1500.00", "-225.50") or numbers.
 * e.g. "1500.00" → "₺1.500", "42.50" → "₺42,50".
 * The value is converted only for display; it is never used in calculations.
 */
export function formatTRY(amount: string | number): string {
  const value = typeof amount === 'string' ? Number(amount) : amount;
  if (!Number.isFinite(value)) return `${amount} TRY`;
  return Number.isInteger(value) ? wholeLira.format(value) : lira.format(value);
}

const quantityFormat = new Intl.NumberFormat('en', { maximumFractionDigits: 2 });

/**
 * Formats an ingredient quantity with its unit for display.
 * e.g. ("250.000", "g") → "250 g", ("1.500", "count") → "1.5".
 */
export function formatQuantity(quantity: string | number, unit: string): string {
  const value = typeof quantity === 'string' ? Number(quantity) : quantity;
  const shown = Number.isFinite(value) ? quantityFormat.format(value) : String(quantity);
  return unit === 'count' ? shown : `${shown} ${unit}`;
}
