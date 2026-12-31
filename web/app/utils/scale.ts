/**
 * Escala da tela. A partir de `big` (1700 px) a letra da raiz passa de 16 px, e tudo que é medido em
 * `rem` cresce junto (main.css). Os gráficos fazem a conta em px do desenho e convertem aqui.
 */
/** Consulta de `useMediaQuery` igual ao ponto de quebra `big`. */
export const BIG_SCREEN = '(min-width: 1700px)'

export const rem = (px: number) => `${px / 16}rem`

/** 1 na tela comum; 1,125 em 1920 px. Lê o documento: só no navegador. */
export const rootScale = () => Number.parseFloat(getComputedStyle(document.documentElement).fontSize) / 16 || 1
