/**
 * Frase com valores da pessoa no meio. Os valores ficam separados do texto para
 * `<PersonalText>` poder trocá-los por "••••" com "Ocultar valores".
 */
export type TextPart = string | { money: number, sign?: boolean, decimals?: number } | { units: number }
