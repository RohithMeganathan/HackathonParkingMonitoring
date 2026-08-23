/** Format normalized plate for display: TN50AK4747 -> TN 50 AK 4747 */
export function formatPlateDisplay(plate: string): string {
  const cleaned = plate.replace(/[^A-Za-z0-9]/g, '').toUpperCase();
  const match = cleaned.match(/^([A-Z]{2})(\d{1,2})([A-Z]{0,3})(\d{1,4})$/);
  if (!match) {
    return plate;
  }
  const [, state, district, series, number] = match;
  return [state + ' ' + district, series, number].filter(Boolean).join(' ');
}
