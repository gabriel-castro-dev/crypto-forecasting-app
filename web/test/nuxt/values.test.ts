import { mountSuspended } from '@nuxt/test-utils/runtime'
import { describe, expect, it } from 'vitest'
import { ChangeValue, MoneyValue, PersonalNumber } from '#components'

const text = async (component: Parameters<typeof mountSuspended>[0], props: object) => (await mountSuspended(component, { props })).text().replaceAll('\u00a0', ' ')

describe('valores na tela', () => {
  it('variação tem seta, sinal e leitura; zero e ausência não têm seta', async () => {
    expect(await text(ChangeValue, { value: 1.12 })).toBe('▲ +1,12%alta de 1,12%')
    expect(await text(ChangeValue, { value: -0.001 })).toBe('0,00%sem variação, 0,00%')
    expect(await text(ChangeValue, { value: null })).toBe('Sem dado')
  })
  it('ocultar valores esconde só o que é da pessoa', async () => {
    const { hidden } = useHiddenValues()
    hidden.value = true
    expect(await text(MoneyValue, { value: 31.06 })).toBe('R$ 31,06')
    expect(await text(MoneyValue, { value: 31.06, personal: true })).toBe('R$ ••••valor oculto')
    expect(await text(PersonalNumber, { value: 200 })).toBe('••••valor oculto')
    hidden.value = false
    expect(await text(PersonalNumber, { value: 200 })).toBe('200')
  })
})
