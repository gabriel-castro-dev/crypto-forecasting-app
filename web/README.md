# O site

É um site em Nuxt 4 e Vue 3 que roda inteiro no navegador e pede tudo à [API](../server/README.md). Preparar o computador: [CONTRIBUTING](../CONTRIBUTING.md). Achar um arquivo: [ONDE-MEXER](../ONDE-MEXER.md).

## Rodar

A partir desta pasta, com o `.env` na raiz do repositório:

```bash
pnpm install
pnpm dev
```

Abre em http://localhost:3000. Para entrar, é preciso [um Supabase seu](../CONTRIBUTING.md#o-que-precisa-de-um-supabase-seu) e a API rodando em `http://localhost:8000`. Sem isso, use os [testes no navegador](#testes) ou a [página de componentes](#ver-os-componentes-sem-supabase).

## As pastas

| Em `app/` | O que tem |
|---|---|
| `pages/` | uma tela por arquivo; o nome do arquivo é o endereço |
| `components/` | peças comuns, na raiz; peças de uma tela só, na pasta dela (`home/`, `holdings/`, `news/`) |
| `composables/` | busca de dados e estado (`use...`) |
| `utils/` | contas, formatação e textos, sem tela. É onde fica a maior parte dos testes |
| `content/mudancas/` | avisos de mudança de regra, um arquivo por aviso |
| `assets/css/` | cores, tamanhos e classes |
| `types/` | tipos da API; `openapi.d.ts` é gerado |
| `layouts/`, `middleware/`, `plugins/` | menu, proteção das telas e o que roda ao abrir |

Componentes, composables e funções de `utils/` funcionam sem `import` dentro dos `.vue`.

## Como uma tela busca dados

1. `useApi()` faz o pedido com o login da pessoa. Se o login venceu, renova e tenta de novo.
2. `useApiData()` guarda a resposta e sabe se ela está carregando, pronta, com erro ou indisponível.
3. `<DataState>` mostra o estado certo.

**Cada bloco da tela tem o seu `DataState`**, para a falha de um não derrubar os outros. Início e Carteira também abrem com a última cópia guardada no aparelho, porque a API gratuita dorme.

## Criar uma tela

O exemplo é uma tela `/cdi`.

1. **Combine o desenho.** Leia o [Design.md](../docs/design/Design.md) e veja em [componentes-v5.md](../docs/design/componentes-v5.md) o que já está pronto.
2. **Crie `app/pages/cdi.vue`:**

   ```vue
   <script setup lang="ts">
   useHead({ title: 'CDI' })

   const api = useApi()
   const cdi = useApiData('cdi:recente', () =>
     api.get('/api/v1/benchmarks/{code}', { params: { path: { code: 'CDI' }, query: { limit: 5 } } }))
   </script>

   <template>
     <div>
       <ScreenHeader title="CDI" />
       <DataState
         :source="cdi"
         loading-label="Carregando o CDI…"
         error-title="Não conseguimos carregar o CDI"
         unavailable-title="O CDI ainda não está disponível"
       >
         <template #default="{ data }">
           <p>{{ data.length }} dias carregados.</p>
         </template>
       </DataState>
     </div>
   </template>
   ```

3. **Mostre no menu**, se for o caso, em `app/utils/nav.ts`. A tela já nasce protegida pelo login.
4. **Teste em `test/e2e/cdi.spec.ts`**, com a resposta da API inventada:

   ```ts
   import { expect, signedIn, test } from './fixtures'

   test('mostra o CDI', async ({ page, api }) => {
     api.answers['GET /benchmarks/CDI'] = [{ date: '2026-12-29', value: 0.05, source: 'bcb' }]
     await signedIn(page)
     await page.goto('/cdi')
     await expect(page.getByText('1 dias carregados.')).toBeVisible()
   })
   ```

   ```bash
   pnpm exec playwright test cdi
   ```

5. **Olhe** no computador e no celular, nos temas claro e escuro, com dados vazios e com a API fora do ar.

## Tipos da API

O site conhece as rotas por um arquivo gerado, então erro de campo aparece no `pnpm typecheck`. Mudou a API? A partir de `server/`:

```bash
uv run python scripts/export_openapi.py ../web/openapi/openapi.json
```

E a partir de `web/`:

```bash
pnpm api:types
```

Envie os dois arquivos no mesmo PR. Nunca edite `openapi.d.ts` à mão.

## Aparência e textos

- **Cores e tamanhos** saem só de `assets/css/tokens.css`, com valores para os temas claro e escuro. Nenhum componente escreve cor. Mudou um valor? Mude também a cópia citada no topo do arquivo.
- **Cor de cada tipo de investimento** vem de `classFill()`, em `utils/asset-class.ts`, sempre junto do nome.
- **Textos:** português do Brasil, frase curta, botão que começa com verbo. Dinheiro, data e porcentagem passam por `utils/format.ts` e `utils/br-format.ts`.
- **Número pessoal** usa `MoneyValue` ou `PersonalNumber`, para o botão de ocultar valores funcionar.

## Acessibilidade

O alvo é a WCAG 2.2 AA, e os testes no navegador conferem parte dela sozinhos. O que depende de você:

- tudo funciona só com o teclado, e o foco vai para onde a pessoa espera;
- um `h1` por tela; botão só de ícone tem nome para leitor de tela;
- área de toque de 44 × 44 pixels;
- cor nunca é a única pista: ganho e perda têm sinal, erro tem ícone e frase.

A lista completa está no [Design.md](../docs/design/Design.md#11-acessibilidade).

## Testes

```bash
pnpm lint
pnpm typecheck
pnpm test
pnpm test:e2e
```

| Pasta | O que testa |
|---|---|
| `test/unit/` | as funções de `utils/`; rápido |
| `test/nuxt/` | busca de dados e componentes |
| `test/e2e/` | o site no navegador, com Supabase e API de mentira (`fixtures.ts`). Rota que você não simular responde 404 |

- Na primeira vez, instale o navegador: `pnpm exec playwright install chromium`.
- Só uma tela, só no computador: `pnpm exec playwright test inicio --project=desktop`.
- Se as portas 4173 e 4174 já estiverem em uso por outra cópia do projeto, o teste abre **o site errado**. Defina outra porta na variável `E2E_PORT`.
- Pouca memória? Acrescente `--workers=1`.

## Ver os componentes sem Supabase

A página `/amostra` mostra os componentes comuns com dados inventados. Ela só existe em `pnpm dev`, e pede login. Para passar por ele:

1. Use os [valores de mentira](../CONTRIBUTING.md#o-que-dá-para-fazer-sem-chave-nenhuma) no `.env`, deixe a **API desligada** e rode `pnpm dev`.
2. Abra http://localhost:3000/login e cole isto no console do navegador (F12). É uma sessão falsa, que só vale no seu computador:

   ```js
   const parte = valor => btoa(JSON.stringify(valor)).replaceAll('=', '')
   const fim = Math.floor(Date.now() / 1000) + 86400
   const user = { id: '11111111-1111-4111-8111-111111111111', email: 'teste@exemplo.com', aud: 'authenticated', role: 'authenticated' }
   localStorage.setItem('sb-example-auth-token', JSON.stringify({
     access_token: `${parte({ alg: 'HS256', typ: 'JWT' })}.${parte({ sub: user.id, exp: fim })}.dGVzdGU`,
     refresh_token: 'teste', token_type: 'bearer', expires_in: 86400, expires_at: fim, user,
   }))
   location.href = '/amostra'
   ```

O aviso "Ligando o servidor" aparece porque a API está desligada.
