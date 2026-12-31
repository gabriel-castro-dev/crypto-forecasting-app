/**
 * Nuxt UI com a cara do Investclaro (v5). As cores vêm de
 * `assets/css/main.css`; aqui ficam tamanho, forma e estados.
 */
const DISABLED = 'disabled:bg-surface-2 aria-disabled:bg-surface-2 disabled:text-dimmed aria-disabled:text-dimmed disabled:opacity-100 aria-disabled:opacity-100'
const FIELD = 'text-default text-base'
const FIELD_OUTLINE = { variant: 'outline', class: { base: 'bg-surface ring-strong' } } as const
const FLOAT = 'bg-surface rounded-panel ring-0 [box-shadow:var(--ic-shadow)]!'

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
      loading: 'i-ph-circle-notch-bold',
      check: 'i-ph-check-bold',
      chevronDown: 'i-ph-caret-down-bold',
      chevronLeft: 'i-ph-caret-left-bold',
      chevronRight: 'i-ph-caret-right-bold',
      chevronUp: 'i-ph-caret-up-bold',
      close: 'i-ph-x-bold',
      external: 'i-ph-arrow-up-right-bold',
      minus: 'i-ph-minus-bold',
      plus: 'i-ph-plus-bold',
      search: 'i-ph-magnifying-glass-bold',
    },
    button: {
      slots: {
        base: `font-semibold justify-center rounded-control transition-[color,background-color,transform] duration-160 active:scale-[.98] disabled:active:scale-100 ${DISABLED}`,
      },
      variants: {
        size: {
          // só ícone no topo da tela: 48 px
          xl: { base: 'min-h-12 px-4 text-base gap-2', leadingIcon: 'size-[1.375rem]', trailingIcon: 'size-[1.375rem]' },
          sm: { base: 'min-h-9 px-3 text-sm gap-1.5', leadingIcon: 'size-4', trailingIcon: 'size-4' },
          md: { base: 'min-h-11 px-4 text-base gap-[0.4375rem]', leadingIcon: 'size-[1.125rem]', trailingIcon: 'size-[1.125rem]' },
          lg: { base: 'min-h-11 px-4 text-base gap-[0.4375rem]', leadingIcon: 'size-[1.125rem]', trailingIcon: 'size-[1.125rem]' },
        },
      },
      compoundVariants: [
        // principal · secundário · texto · apagar
        { color: 'primary', variant: 'solid', class: 'hover:bg-primary-hover active:bg-primary-hover disabled:bg-surface-2 aria-disabled:bg-surface-2' },
        { color: 'neutral', variant: 'outline', class: 'bg-(--ic-soft) ring-0 text-default hover:bg-surface-2-hover active:bg-surface-2-hover disabled:bg-surface-2' },
        { color: 'primary', variant: 'ghost', class: 'px-2.5 text-default underline underline-offset-3 hover:bg-surface-2 active:bg-surface-2' },
        { color: 'primary', variant: 'link', class: 'text-default hover:text-default underline underline-offset-3' },
        { color: 'error', variant: 'outline', class: 'bg-(--ic-soft) ring-0 text-fall hover:bg-error-soft active:bg-error-soft disabled:bg-surface-2' },
        { color: 'neutral', variant: 'ghost', class: 'text-toned hover:text-default hover:bg-surface-2 active:bg-surface-2' },
        // enviando: bloqueado, mas com a cara de sempre
        { loading: true, color: 'primary', variant: 'solid', class: 'disabled:bg-primary aria-disabled:bg-primary disabled:text-inverted disabled:ring-0' },
        { loading: true, color: 'neutral', variant: 'outline', class: 'disabled:bg-(--ic-soft) disabled:text-default disabled:ring-0' },
        { loading: true, color: 'primary', variant: 'ghost', class: 'disabled:bg-transparent disabled:text-default disabled:ring-0' },
        // só ícone: alvo de 44 px
        { size: ['md', 'lg'], square: true, class: 'size-11 p-0' },
        { size: 'xl', square: true, class: 'size-12 p-0' },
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
    select: {
      compoundVariants: [FIELD_OUTLINE],
      slots: { base: FIELD, content: FLOAT },
      variants: { size: fieldSizes },
    },
    selectMenu: {
      compoundVariants: [FIELD_OUTLINE],
      slots: { base: FIELD, content: FLOAT },
    },
    formField: {
      slots: {
        label: 'text-[0.9375rem] font-semibold',
        container: 'mt-1.5',
        help: 'mt-1.5 text-sm text-dimmed',
        error: 'ic-field-error mt-1.5 text-sm text-fall',
      },
    },
    badge: {
      variants: { size: { md: { base: 'rounded-option px-2 py-0.5 text-sm leading-5 font-semibold' } } },
      compoundVariants: [{ color: 'neutral', variant: 'outline', class: 'bg-surface-2 ring-0 text-default' }],
    },
    switch: {
      slots: {
        root: 'min-h-11 items-center',
        base: 'data-[state=unchecked]:bg-strong',
        thumb: 'bg-surface shadow-none group-data-[state=checked]:bg-(--ic-on-primary)',
        label: 'text-[0.9375rem]',
        description: 'text-sm text-dimmed',
      },
    },
    modal: {
      slots: { content: FLOAT },
      variants: { overlay: { true: { overlay: 'bg-(--ic-veil)' } } },
    },
    drawer: { slots: { content: 'bg-surface ring-0', overlay: 'bg-(--ic-veil)' } },
    popover: { slots: { content: FLOAT } },
    dropdownMenu: { slots: { content: FLOAT } },
    tooltip: { slots: { content: 'h-auto bg-surface rounded-control ring-0 px-3 py-1.5 text-sm [box-shadow:var(--ic-shadow)]!' } },
    toast: { slots: { root: 'bg-surface rounded-panel ring-0 [box-shadow:var(--ic-shadow)]!' } },
    skeleton: { base: 'animate-none rounded-option bg-surface-2' },
  },
})
