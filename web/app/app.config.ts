/**
 * Nuxt UI com a cara do Investclaro (docs/design/Design.md, seção 6). As cores vêm de
 * `assets/css/main.css`; aqui ficam tamanho, forma e estados.
 */
const DISABLED = 'disabled:bg-surface-2 aria-disabled:bg-surface-2 disabled:text-dimmed aria-disabled:text-dimmed disabled:ring disabled:ring-inset disabled:ring-line disabled:opacity-100 aria-disabled:opacity-100'
const FIELD = 'text-default text-base'
const FIELD_OUTLINE = { variant: 'outline', class: { base: 'bg-surface ring-strong' } } as const
const FLOAT = 'bg-surface rounded-panel ring-line shadow-[var(--ic-shadow)]'

const fieldSizes = {
  md: { base: 'min-h-12 px-3.5 text-base' },
  lg: { base: 'min-h-12 px-3.5 text-base' },
}

export default defineAppConfig({
  ui: {
    colors: {
      primary: 'petrol',
      neutral: 'zinc',
    },
    icons: {
      loading: 'i-lucide-loader-circle',
    },
    button: {
      slots: {
        base: `font-[550] justify-center transition-[color,background-color,transform] duration-160 active:scale-[.98] disabled:active:scale-100 ${DISABLED}`,
      },
      variants: {
        size: {
          sm: { base: 'min-h-9 px-3 text-sm gap-1.5', leadingIcon: 'size-4', trailingIcon: 'size-4' },
          md: { base: 'min-h-11 px-[18px] text-[0.9375rem] gap-2', leadingIcon: 'size-5', trailingIcon: 'size-5' },
          lg: { base: 'min-h-11 px-[18px] text-[0.9375rem] gap-2', leadingIcon: 'size-5', trailingIcon: 'size-5' },
        },
      },
      compoundVariants: [
        // principal · secundário · texto · apagar
        { color: 'primary', variant: 'solid', class: 'hover:bg-primary-hover active:bg-primary-hover disabled:bg-surface-2 aria-disabled:bg-surface-2' },
        { color: 'neutral', variant: 'outline', class: 'bg-surface ring-strong text-default hover:bg-surface-2 active:bg-surface-2 disabled:bg-surface-2' },
        { color: 'primary', variant: 'ghost', class: 'px-2.5 text-link hover:bg-surface-2 active:bg-surface-2' },
        { color: 'primary', variant: 'link', class: 'text-link hover:text-link underline' },
        { color: 'error', variant: 'outline', class: 'bg-transparent ring-fall text-fall hover:bg-fall-soft active:bg-fall-soft' },
        { color: 'neutral', variant: 'ghost', class: 'text-toned hover:text-default hover:bg-surface-2 active:bg-surface-2' },
        // enviando: bloqueado, mas com a cara de sempre
        { loading: true, color: 'primary', variant: 'solid', class: 'disabled:bg-primary aria-disabled:bg-primary disabled:text-inverted disabled:ring-0' },
        { loading: true, color: 'neutral', variant: 'outline', class: 'disabled:bg-surface disabled:text-default disabled:ring-strong' },
        { loading: true, color: 'primary', variant: 'ghost', class: 'disabled:bg-transparent disabled:text-link disabled:ring-0' },
        // só ícone: alvo de 44 px
        { size: ['md', 'lg'], square: true, class: 'size-11 p-0' },
      ],
    },
    input: {
      slots: { base: FIELD },
      variants: { size: fieldSizes },
      compoundVariants: [
        FIELD_OUTLINE,
        { color: 'error', highlight: true, class: 'ring-2 ring-fall' },
      ],
    },
    inputMenu: {
      compoundVariants: [FIELD_OUTLINE],
      slots: { base: FIELD, content: FLOAT, item: 'px-3 py-2.5 text-[0.9375rem] data-highlighted:not-data-disabled:before:bg-surface-2' },
      variants: { size: fieldSizes },
    },
    selectMenu: {
      compoundVariants: [FIELD_OUTLINE],
      slots: { base: FIELD, content: FLOAT },
    },
    formField: {
      slots: {
        label: 'text-[0.9375rem] font-[550]',
        container: 'mt-1.5',
        help: 'mt-1.5 text-[0.8125rem] text-dimmed',
        error: 'ic-field-error mt-1.5 text-sm text-fall',
      },
    },
    badge: {
      variants: { size: { md: { base: 'rounded-[6px] px-2 py-0.5 text-[0.8125rem] leading-5 font-[550]' } } },
      compoundVariants: [{ color: 'neutral', variant: 'outline', class: 'bg-transparent ring-strong text-toned' }],
    },
    switch: {
      slots: {
        root: 'min-h-11 items-center',
        base: 'data-[state=unchecked]:bg-strong',
        thumb: 'bg-surface shadow-none group-data-[state=checked]:bg-(--ic-on-primary)',
        label: 'text-[0.9375rem]',
        description: 'text-[0.8125rem] text-dimmed',
      },
    },
    modal: {
      slots: { content: FLOAT },
      variants: { overlay: { true: { overlay: 'bg-(--ic-veil)' } } },
    },
    drawer: { slots: { content: 'bg-surface ring-line', overlay: 'bg-(--ic-veil)' } },
    popover: { slots: { content: FLOAT } },
    dropdownMenu: { slots: { content: FLOAT } },
    tooltip: { slots: { content: 'h-auto bg-surface rounded-option ring-line px-3 py-1.5 text-[0.8125rem] shadow-[var(--ic-shadow)]' } },
    toast: { slots: { root: 'bg-surface rounded-panel ring-line shadow-[var(--ic-shadow)]' } },
    skeleton: { base: 'animate-none rounded-option bg-surface-2' },
  },
})
