# Academic Search — Roadmap

O quadro é a única lista do que está aberto. O histórico (sessões, decisões e ideias descartadas) vem depois dele.

## Quadro

Atualizado em 2026-12-22. `[ ]` aberto · `[~]` em andamento · `[x]` feito (com a data) · `[-]` descartado (com o motivo).
P1 = resultado errado, dado perdido ou trava o próximo lançamento · P2 = fazer a seguir · P3 = bom ter.
O ID não muda e não é reaproveitado; use-o na mensagem do commit.

O projeto está em manutenção, mas o SciKeywordMap o usa como motor de busca: o que muda aqui chega lá quando ele fixa um
commit novo em `requirements.txt`.

### Erros

- [ ] **AS-07** · P2 · `http_get` repete a chamada sem verificar o certificado quando a verificação falha (`utils.py:30` e
  `:54`). Atrás de um proxy isso entrega as chaves a quem estiver no meio. Decidir: exigir `HTTPX_VERIFY_SSL=false`
  em vez de cair sozinho.
- [ ] **AS-15** · P3 · Uma busca que traz menos que o mínimo pedido nunca é lida do cache e gasta cota a cada
  clique. Na página o mínimo é `min(3 x limite, 100)` (`web.py:65`); na linha de comando é o limite
  (`cli.py:43`). Só Elsevier (teto de 25) com limite 9 ou mais cai sempre nisso na página. Reproduzido
  em 2026-12-22 na página, com um provedor falso de 20 artigos; na linha de comando, lido, não rodado. Pronto
  quando: repetir a busca não chamar a API.
- [ ] **AS-16** · P2 · Enquanto uma fonte falha, a busca com todas nunca vem do cache: cada repetição consulta de
  novo as que responderam e gasta cota (`cli.py`, `web.py`, chave do `cache.store`). Reproduzido em 2026-12-22
  com provedores falsos. Depois do AS-05 isso é o caso comum sem chave do Semantic Scholar: cada 429 faz a
  repetição gastar cota da Elsevier. Decidir: aceitar, ou só tentar de novo a fonte que falhou depois de alguns
  minutos.
- [ ] **AS-17** · P2 · Artigo oculto com DOI volta se vier de outra base: o OpenAlex dá `https://doi.org/10.x`,
  Elsevier e Semantic Scholar dão `10.x`, e `_hide_key` guarda o texto como veio (`web.py:233`). Lido, não
  rodado, em 2026-12-22. Pronto quando: ocultar a cópia de uma base esconder a das outras, sem perder as chaves
  já gravadas.

### Depois

- [ ] **AS-09** · P3 · Filtro "Excluir retratados" na página e `--no-retracted` na linha de comando.
- [ ] **AS-10** · P3 · Exportar em ABNT, ao lado de RIS, BibTeX, TSV e xlsx (o RIS saiu em 2026-12-22, com o AS-19).
- [ ] **AS-11** · P3 · Preencher o que falta por base: `publisher` e `concepts` no Semantic Scholar; `keywords` a partir de
  `index_terms` (IEEE) e `authkeywords` (Scopus).
- [ ] **AS-12** · P3 · `search "termo"` sem o subcomando `main`; medir acertos do cache de embeddings.
- [ ] **AS-13** · P3 · Conferir README.md e README.pt-BR.md juntos a cada edição (não há checagem automática).

### Esperando

- [ ] **AS-14** · P3 · Chave do IEEE (https://developer.ieee.org/). Sem ela o provedor devolve lista vazia e nunca foi testado
  contra a API real.

### Feito desde o quadro

- [x] 2026-12-22 — **AS-21**: o que a revisão independente achou nos exportadores, corrigido: a limpeza de marcação
  comia comparações ("T<Tc and H>Hc"); os links eram decodificados como HTML; link, url e doi escapavam da guarda
  de fórmula nas planilhas; uma quebra de linha num DOI criava registros no RIS; um autor com 3 vírgulas quebrava o
  BibTeX; cada embedding guardado prendia o lote inteiro na memória. O CSV agora leva BOM (acentos no Excel). A
  versão do pacote passou a 0.2.0: sem isso o pip não reinstala de um commit novo.
- [x] 2026-12-22 — **AS-20**: a tela em Streamlit é legada (avisos na tela, nos READMEs e no CLAUDE.md). A busca do
  SciKeywordMap faz o que ela fazia: filtros, buscas recentes, ocultar (também os exportados) e restaurar, baixar a
  base de retratações e exportar TSV, xlsx, BibTeX, RIS e CSV. Ficaram de fora o agrupamento por tópico (o mapa de
  keywords de lá cumpre o papel), apagar ocultos com mais de 90 dias e Scopus e IEEE (lá só entram bases abertas).
  Os artigos já ocultados aqui não passam para lá. Decisão: não apagar, porque é a única tela com essas duas bases.
- [x] 2026-12-22 — **AS-19**: o que o SciKeywordMap precisa para juntar a busca ao mapa. Os exportadores saíram do
  `web.py` para `export.py`, sem Streamlit (BibTeX, RIS, CSV, TSV e xlsx), e a linha de comando passou a usar o
  mesmo módulo: o BibTeX dela não escapava chaves nem `%`, então um título podia quebrar o arquivo. Cada artigo
  traz `score_parts` (as 4 parcelas, que somam o score) e `SearchResult.counts` diz quantos registros cada base
  trouxe antes de tirar as duplicatas. `ranking.get_model()` é público, para quem usa o motor não carregar o
  modelo duas vezes. 114 testes; ruff limpo; BibTeX conferido com `pybtex` e RIS com `rispy`.
- [x] 2026-12-22 — **AS-18**: as 4 bases cortavam a lista de autores em 5, então a referência exportada saía
  incompleta. Agora guardam todos; a tela mostra 5 e "et al.". Resultados já no cache seguem com 5 até expirar
  (24 h).
- [x] 2026-12-22 — **AS-06**: artigo do ano que vem conta como deste ano, e o ano é lido a cada busca.
- [x] 2026-12-22 — **AS-08**: o cache de embeddings em memória guarda os 5.000 usados mais recentemente.
- [x] 2026-12-22 — Testes das cinco correções abaixo: 101 passando; ruff limpo.
- [x] 2026-12-22 — **AS-05**: o 429 do Semantic Scholar vira fonte com falha (`Semantic Scholar HTTP 429 (rate
  limit)`), que a tela avisa e o cache não toma por resultado completo. Sem chave isso aparece em buscas seguidas.
- [x] 2026-12-22 — **AS-04**: a chave de ocultar artigo sem DOI usa SHA-256 do título. Artigos sem DOI ocultados
  antes continuam listados na aba Hidden, mas a chave antiga já não casava depois de reiniciar.
- [x] 2026-12-22 — **AS-03**: um resultado parcial é guardado só sob as fontes que responderam. A busca seguinte
  com todas consulta de novo a que falhou, e o termo continua nas buscas recentes. Custo: enquanto uma fonte
  falha, a busca com todas não vem do cache (AS-16). Rejeitado: não guardar nada, o que também tiraria o termo
  das buscas recentes e a busca só nas fontes que responderam.
- [x] 2026-12-22 — **AS-02**: o erro do IEEE é só `IEEE HTTP <status>` e o logger do httpx fica em WARNING, como
  no OpenAlex.
- [x] 2026-12-22 — **AS-01**: as fontes entram na chave do cache (coluna `sources`). Entradas gravadas antes não
  dizem de quais fontes vieram, então não são reaproveitadas: cada busca é refeita uma vez. Rejeitado: tratá-las
  como "todas as fontes", o que manteria o erro por até 24 h.
- [x] 2026-12-21 — Revisão do código e dos documentos: 5 erros reproduzidos (AS-01 a AS-04 e AS-06); este quadro criado a
  partir do `ROADMAP.txt`; READMEs, CONTRIBUTING e CLAUDE.md corrigidos (número de testes, campos do IEEE, nome deste
  arquivo). Testes: 87 passando; ruff limpo.

## Histórico

STATUS 2026-10-28: PROJETO CONCLUIDO. Em uso com OpenAlex, Elsevier/Scopus
(chave institucional funcionando) e Semantic Scholar. Sem chave do IEEE: o
provedor existe, mas nunca foi testado com chave real. Nada pendente alem de
manutencao.

### SESSAO 2026-12-04 — CONCLUIDO (motor reutilizado pelo SciKeywordMap)

- [x] Pacote renomeado de `src` para `academic_search` (src layout:
    src/academic_search/). Motivo: o SciKeywordMap vai instalar este projeto
    como biblioteca para a sua pagina de busca, e um pacote chamado `src` nao
    se instala limpo em outro projeto (nome generico, colide). Comandos
    `search` e `academic-web` mantem os nomes; caminhos de cache, retractions
    e .env continuam na raiz do repositorio (parents[2]).
    Rejeitado: copiar os provedores para o SciKeywordMap (duas copias que
    divergem) e juntar os repositorios (este e publico, o outro privado).
- [x] Article.keywords: keywords por artigo do OpenAlex (maior score primeiro,
    minusculas, sem repeticao), salvas no cache SQLite (coluna nova migrada).
    Sao a materia-prima do mapa de keywords do SciKeywordMap; os 5 `concepts`
    sao genericos demais para isso. tests/test_openalex.py (3 testes).
- [x] OPENALEX_API_KEY opcional: desde fev/2026 requisicoes sem chave dividem
    uma cota diaria pequena por IP; um site publico precisa da chave propria.
    Buscas ja em cache de antes desta mudanca ficam sem keywords ate expirarem.
- [x] Correcoes da revisao (work-reviewer) antes de virar biblioteca:
    - Chave do OpenAlex vazava: raise_for_status() poe a URL inteira (com
      api_key) na mensagem, que o web.py mostra ao usuario e loga. Agora o erro
      e so "OpenAlex HTTP <status>" e o logger do httpx fica em WARNING.
      OPENALEX_EMAIL/OPENALEX_API_KEY lidos na chamada, nao no import.
    - Instalado como biblioteca, parents[2] caia dentro do venv do outro
      projeto (talvez somente leitura, some com o venv). paths.py: raiz do repo
      num checkout, ~/.academic-search instalado, ACADEMIC_SEARCH_HOME manda.
    - engine.py: search_all() unico (cli.py e web.py tinham copias) e
      search() publico (busca + ranking + retratados) para o SciKeywordMap.
    - keywords=None explicito nos outros provedores (regra do CLAUDE.md).
    - Testes: request do OpenAlex pede keywords, chave fora do erro, engine,
      paths. 85 testes.
- [x] Retraction Watch com espelho: em 2026-12-04 a URL do Crossref Labs
    respondia 503; download() tenta ela e depois a copia do proprio Crossref no
    GitLab (mesmas colunas). So aceita a resposta se for o CSV (comeca com
    "Record ID,"), para uma pagina de erro com 200 nao apagar um cache bom.
    Verificado: 68,7 MB, 65.301 DOIs retratados. 87 testes.
    Pendente (**AS-05** e **AS-11**): Semantic Scholar sem chave devolve lista vazia no
    429 em vez de falhar, entao a interface nao avisa; IEEE index_terms e
    Scopus authkeywords poderiam preencher keywords.

### SESSAO 2026-11-04 — CONCLUIDO

- [x] CI no GitHub Actions (.github/workflows/ci.yml)
    ubuntu-latest + uv: `ruff check src/ tests/` e `pytest`. Nenhum teste
    toca a rede nem precisa de chave, entao o CI roda sem segredos.

- [x] Lint zerado (87 achados -> 0)
    Corrigidos de verdade: imports nao usados (count_hidden em web.py,
    numpy/pytest nos testes), variavel morta best_k em clustering.py, ordem
    de imports. Configurados, com o motivo no pyproject: E501 ignorado
    (URLs e markup do Streamlit ficam piores quebrados) e E402 so em
    src/web.py (o shim de sys.path tem de vir antes dos imports de src.*).
    Rejeitado: rodar `ruff format` na arvore toda (14 arquivos, diff grande
    sem ganho de comportamento).

- [x] pyproject.toml com license = "MIT", descricao real, autor, URLs e readme.
    Badges de CI e licenca e secao "License" nos dois READMEs.

### SESSAO 2026-09-09 — CONCLUIDO

- [x] README reescrito em ingles e reestruturado para publico externo
    Motivo: o repo virou portfolio para clientes freelance e vagas. O README
    antigo era em portugues e organizado para contribuidor, nao para quem
    decide em 15 segundos se vale ler. Nova ordem: hook de uma linha ->
    "por que existe" -> screenshot -> "o que e dificil aqui" (dedup
    cross-provider, ranking ponderado, retratacoes, isolamento de falhas)
    -> tabela de fontes -> galeria -> instalacao -> uso -> arquitetura.

- [x] README.pt-BR.md criado
    Traducao/espelho do README em ingles, linkado no topo dos dois arquivos.
    Manter os dois em sincronia ao editar qualquer um.

- [x] CONTRIBUTING.md criado
    Todo o conteudo de "Para quem vai desenvolver" saiu do README: estrutura
    do projeto, responsabilidade por modulo, fluxo de dados, comandos de dev,
    convencoes, guia de novo provider, workflow pre-edicao.

- [x] Screenshots reais do app web em docs/screenshots/
    01-search-overview, 02-ranked-results, 03-result-details, 04-filters,
    05-export-bibtex. Capturadas com o Streamlit rodando local.

- [x] main.py removido
    Stub do `uv init`, sem nenhum import ou referencia no codigo.

- [x] Auditoria de segredos no historico do git
    .env, academic_cache.db e retractions_cache.csv: ignorados e nunca
    commitados em nenhum commit. So .env.example esta versionado (vazio).

- [x] UI e CLI traduzidos para ingles (portfolio)
    Motivo: o repo e portfolio para clientes de lingua inglesa; screenshots
    com rotulos em portugues contradiziam o README. web.py (112 strings) e
    cli.py (22 strings) traduzidos: abas Busca/Exportar/Ocultos -> Search/
    Export/Hidden, [RETRATADO] -> [RETRACTED], cabecalhos da tabela Rich,
    labels de filtro, mensagens de erro e comentarios internos.
    MUDANCA DE SAIDA: cabecalhos do export TSV/xlsx passaram de
    Revista/Autor/Ano/Conteudo/Titulo/Link para Journal/Author/Year/
    Content/Title/Link; nomes de arquivo (resultados.csv -> results.csv,
    referencias.bib -> references.bib) e a nota BibTeX ("Citacoes:" ->
    "Cited by:") tambem mudaram. Planilhas antigas com cabecalho em
    portugues precisam ser reajustadas.
    Variaveis internas renomeadas junto: tab_busca/tab_ocultos ->
    tab_search/tab_hidden, ocultar_apos -> hide_after, ocultos ->
    hidden_entries. Label de cluster "Resultados" -> "Results"
    (test_clustering.py atualizado).

- [x] FIX: download do Retraction Watch quebrado atras de proxy corporativo
    retractions.download() usava httpx.Client cru, sem verify=_VERIFY_SSL e
    sem o fallback que utils.http_get() tem. Em rede com certificado
    self-signed falhava sempre com CERTIFICATE_VERIFY_FAILED — a feature de
    deteccao de retratacoes era inutilizavel nesta maquina.
    Fix: novo utils.http_get_sync() (mesma logica de fallback do http_get,
    versao blocking); retractions.download() passou a usa-lo. Validado:
    63.225 DOIs baixados, e a busca pelo estudo Surgisphere/Lancet marca
    [RETRACTED] no card. Convencao registrada em CLAUDE.md e CONTRIBUTING.md:
    nunca chamar httpx direto, sempre via utils.

- [x] Screenshot de retratacao capturado
    docs/screenshots/06-retraction-flag.jpg — estudo Surgisphere/Lancet
    (Mehra et al., 2020, 1.251 citacoes) sinalizado em vermelho no topo.
    Todos os 6 screenshots refeitos com a UI ja em ingles.

- [x] ruff adicionado ao grupo dev
    CLAUDE.md e CONTRIBUTING.md documentavam `uv run ruff check src/` mas
    ruff nao estava em nenhuma dependencia — o comando falhava com
    "program not found". `uv add --dev ruff` (0.16.6).
    NOTA: `ruff check src/ tests/` acusa 87 erros PRE-EXISTENTES (60 E501,
    15 E402, 8 I001, 3 F401, 1 F841). Os E402 em web.py sao intencionais
    (insercao no sys.path antes dos imports). Nao foram corrigidos nesta
    sessao — decisao pendente, ver abaixo.

- [x] .gitignore: inconsistencia do .vscode resolvida
    .vscode/settings.json estava versionado apesar de .gitignore listar
    .vscode/. Resolvido mantendo o arquivo (config util de ruff-on-save
    compartilhada) e trocando a regra por `.vscode/*` + `!.vscode/settings.json`.

- [x] CLAUDE.md alinhado
    `uv pip install -e .` -> `uv sync` (o que o README manda e o que funciona),
    nomes das abas em ingles, e a secao de HTTP/SSL compartilhado documentada.

### SESSAO 2026-05-29 — CONCLUIDO

- [x] Provider Semantic Scholar (4a fonte)
    Novo src/providers/semanticscholar.py via Graph API (paper/search,
    fields=title,year,abstract,authors,venue,externalIds,citationCount,
    openAccessPdf,publicationTypes,journal). Chave opcional
    SEMANTIC_SCHOLAR_API_KEY (header x-api-key); sem chave usa tier anonimo.
    Resiliencia: ssl via utils.http_get, sleep 0.2s antes da request e
    soft-fail (retorna []) em HTTP 429. venue_type normalizado a partir de
    publicationTypes; publisher/concepts ficam None por ora.
    Integrado em cli.py e web.py (_search_all + _PROVIDER_NAMES + _ALL_SOURCES)
    e em ranking.SOURCE_WEIGHTS ("semanticscholar": 0.85). .env.example atualizado.

- [x] Rework do limite — cap no total, nao por-provedor
    Sintoma: buscar 10 retornava 200. Causa: web._fetch buscava max(limit*4,200)
    por provedor e o rotulo "N de M" exibia o pool inteiro. Fix: ambos os
    orquestradores buscam min(limit*3,100) candidatos por provedor; pipeline
    fetch -> dedup -> rank -> filtros -> truncar em limit. CLI alinhado ao web.

- [x] Remocao da paginacao "carregar mais"
    SUPERSEDE o item [x] "Paginacao / carregar mais" de 2026-05-09.
    display_limit, "Mostrar mais" e "Recolher" removidos. O slider de limite
    agora e o teto direto da lista exibida (re-fatia o pool ja buscado ao
    arrastar, sem nova chamada a API).

- [x] Rotulo de contagem corrigido + falhas de provedor sempre visiveis
    Antes mostrava "10 de 200" (enganoso). Agora: "N artigo(s) encontrados,
    R candidato(s) avaliado(s), D duplicata(s) removida(s)" em busca fresca;
    so "N artigo(s) encontrados (cache)" em cache hit. Aviso de provedores
    indisponiveis saiu do else de "if not sliced" — uma queda total nao se
    disfarca mais de "nenhum resultado para os filtros".

- [x] Fix StreamlitAPIException no botao de busca recente
    Atribuir st.session_state.query_input apos instanciar o widget quebrava.
    Agora usa callback on_click (_set_query_from_recent) + key pre-inicializada.

- [x] Docs: ROADMAP.txt agora e a fonte unica do roadmap
    CLAUDE.md aponta para este arquivo no topo ("ler antes de qualquer task")
    e nao duplica mais o roadmap. CLAUDE.md tambem corrigido: comando CLI usa
    subcomando `main`, e a suite de testes (pytest) passou a ser documentada.

### ALTA PRIORIDADE — CONCLUIDO EM 2026-05-09

- [x] Cache limit-aware
    Busca com limit=10 cacheia 10. Pedido posterior com limit=30 retornava
    apenas 10. Fix: sempre buscar/armazenar com um teto maior (CACHE_FETCH_LIMIT=50)
    e fatiar na leitura. Se limit pedido excede o cache, invalida e refaz.

- [x] Melhor UI de erro por provedor
    Exibir a mensagem real do erro (ex: "401 Unauthorized") por provider,
    nao apenas o nome. Guardado em session_state.provider_errors como dict.

- [x] Filtros na pagina de busca
    Filtrar resultados por: intervalo de ano, tipo de publicacao
    (journal/conference/book/other), fonte (openalex/elsevier/ieee),
    e open access. Todos os campos ja existem no Article.

### MEDIA PRIORIDADE — CONCLUIDO EM 2026-05-09

- [x] Testes (2026-05-09)
    49 testes cobrindo: dedup_articles + _normalize_doi + Article hash/eq
    (tests/test_utils.py, 18 casos), ranking — keyword similarity, recency,
    citations, score_articles edge cases (tests/test_ranking.py, 18 casos),
    cache store/get/TTL/min_size/hidden articles (tests/test_cache.py, 13 casos).

- [x] Paginacao / "carregar mais" (2026-05-09)
    Implementada dentro do pool cacheado (sem novas chamadas a API).
    Nova busca nao e disparada — somente incrementa display_limit em 10.
    Botao "Recolher" volta ao tamanho inicial.
    Decisao: paginacao com novas chamadas a API foi descartada por risco
    de quota nas APIs institucionais (Elsevier/IEEE).
    NOTA (2026-05-29): REMOVIDA — substituida pelo slider de limite que fatia
    o pool diretamente. Ver secao SESSAO 2026-05-29.

- [x] Cache de embeddings em memoria (2026-05-09)
    Dict em processo (_embedding_cache em ranking.py) mapeia DOI/titulo
    -> tensor. Artigos ja vistos nao sao re-encodados pelo sentence-transformers.
    Persiste enquanto o processo Streamlit estiver rodando.

### BAIXA PRIORIDADE — CONCLUIDO EM 2026-05-09

- [x] Migrar print() para logging (2026-05-09)
    web.py e ranking.py: print() substituido por logger.warning().
    cli.py usa console.print() do Rich — correto, nao alterado.

- [x] Limpeza automatica de ocultos (2026-05-09)
    cache.py: sweep_hidden(days=90) remove entradas antigas.
    cache.py: count_hidden() para consulta rapida.
    Aba Ocultos: botao "Limpar antigos (90d)", aviso ao atingir 100+
    entradas, e data de quando cada artigo foi ocultado.

- [x] Filtros avancados no CLI (2026-05-09)
    Flags adicionadas ao comando main:
    --year-from, --year-to, --source/-s (repetivel), --oa-only
    Filtros aplicados pos-busca sobre os campos existentes em Article.

### MEDIA PRIORIDADE

- (**AS-14**) P7 — Renovar IEEE API key
    Complexidade: TRIVIAL (nao-codigo)
    Arquivos: .env
    Estado: IEEE_API_KEY=  (vazia) na linha 3 do .env. Provider funciona
    mas retorna lista vazia. Filtro de fonte na UI mostra "ieee" sem nunca
    trazer resultados. Acao: obter chave em https://developer.ieee.org/
    e adicionar no .env. Nao toca codigo.

### BAIXA PRIORIDADE

### ESTADO ATUAL

Concluidos:
- Quick wins (P8, P2, P4, P3) em 2026-05-09
- Mediums (P1, P5, P6) em 2026-05-09
- Sessao 2026-05-29: provider Semantic Scholar, rework do limite, remocao
      da paginacao, rotulo de contagem, falhas de provedor sempre visiveis

Pendentes:
- P7 — IEEE API key (externo, nao-codigo): **AS-14**

As ideias que estavam listadas aqui foram para o quadro em 2026-12-21 (AS-06, AS-09 a AS-13). A de
lint saiu da lista: os 87 erros foram zerados em 2026-11-04.

### DESCARTADAS

- [-] Resumos em portugues via Anthropic Haiku
    Avaliado: traduzir/resumir abstracts em portugues sob demanda.
    Custo estimado: ~$0.005 por sessao tipica (com cache + sob demanda).
    Decisao: descartado. Justificativa principal ("maior parte dos artigos
    sem resumo") deixou de valer apos fix do view=COMPLETE no Elsevier
    (passou de 100% sem abstract para 0%). OpenAlex ainda tem 36% sem
    abstract mas LLM nao tem o conteudo do paper para gerar resumo
    confiavel — risco de hallucination. Reavaliar se a equipe quiser
    traducao automatica de abstracts em ingles para portugues.

### CONCLUIDO (historico)

- [x] Fix Elsevier venue_type sempre retornava "other" (2026-05-09)
    O provider usava subtypeDescription (tipo de documento: Article, Review)
    no lugar de prism:aggregationType (tipo de venue: Journal, Conference
    Proceedings, Book Series). Corrigido para usar o campo certo.
    Labels do filtro de tipo de publicacao melhorados (journal -> Journal,
    repository -> Repositorio (preprint), etc.).

- [x] Cache SQLite com TTL 24h (SQLAlchemy)
- [x] Provider Elsevier (Scopus Search API)
- [x] Provider IEEE (ieeexploreapi)
- [x] Ranking semantico com sentence-transformers (fallback keyword)
- [x] Interface web Streamlit (busca, selecao, exportacao, ocultos)
- [x] Exportacao TSV / xlsx / BibTeX
- [x] Dedup cross-provider com normalizacao de DOI
- [x] Fix URL Elsevier (era URL da API, agora doi.org)
- [x] Fix timezone no cache (naive UTC)
- [x] Fix inversao de pesos no ranking para artigos novos
- [x] OpenAlex email via OPENALEX_EMAIL no .env
- [x] HTTPX_VERIFY_SSL via env (proxies corporativos)

- [x] Fix badge "filtros ativos" sempre contava +2 (2026-05-09)
    n_active comparava sorted(f_sources) != _ALL_SOURCES, mas _ALL_SOURCES nao
    estava em ordem alfabetica — comparacao sempre True. Trocado para set != set.
    Mesma correcao em _apply_filters para o filtro de tipos.

- [x] Fix entry point Streamlit silenciava erros do _app() (2026-05-09)
    `try/except Exception: pass` em volta do `_app()` engolia bugs reais.
    Substituido por `try/except ImportError` em volta apenas do import — erros
    dentro do _app() agora propagam normalmente.

- [x] Fix Elsevier 100% sem abstract (2026-05-09)
    Provider nao passava view=COMPLETE na requisicao. View padrao STANDARD
    nao inclui dc:description (abstract). Resultado: 100% dos artigos da
    Elsevier vinham sem abstract, degradando ranking semantico, exportacao
    BibTeX e UI. Apos fix: 0% sem abstract (vs 36% no OpenAlex, esperado).

- [x] Renomear cache.set -> cache.store (2026-05-09)
    A funcao publica `def set(query, articles)` em cache.py shadowa o builtin
    `set()` em todo o modulo, quebrando qualquer chamada interna a set(rows).
    Renomeada para `cache.store()`. Atualizado cli.py, web.py, tests/test_cache.py.

- [x] Fix Article.__hash__/__eq__ nao normalizavam DOI (2026-05-09)
    Mesmo bug que dedup_articles tinha — OpenAlex retorna DOI com prefixo,
    Elsevier retorna bare. Article posto em set/dict nao deduplicava
    corretamente. Tambem: __eq__ nao verificava isinstance, gerando
    AttributeError ao comparar com nao-Article. Adicionado _norm_doi local
    em models.py (mirror de utils._normalize_doi para evitar import circular).

- [x] Mediums P1/P5/P6 (2026-05-09)
    P1 — Persistir embeddings no SQLite: nova tabela article_embeddings
         (key, vec BLOB, dim, created_at) em cache.py. ranking.py agora
         tem hierarquia 3-camadas: dict in-memoria -> SQLite -> encode novo.
         Embeddings sobrevivem reinicio do processo Streamlit/CLI.
         Funcoes: cache.get_embeddings_batch, store_embeddings_batch, count_embeddings.
    P5 — Detectar papers retratados (Retraction Watch): novo modulo
         src/retractions.py. Cache local do CSV (~64MB) com TTL 7 dias.
         Article.retracted: bool | None novo campo. Coluna nova com
         migration. Web: badge ":red[**[RETRATADO]**]" nos cards + sidebar
         "Retraction Watch" com botao baixar/atualizar. CLI: marca artigos
         + comando `search refresh-retractions`. mark_retracted() e silent
         no-op quando cache local nao existe (download opt-in).
    P6 — Agrupamento por topico: novo modulo src/clustering.py.
         K-means com auto-K via silhouette score (max 5 clusters, min 2
         artigos por cluster). Inferencia de rotulo via top tokens dos
         titulos (stop-words filtradas). Toggle "Agrupar por topico" no
         expander de filtros. Cards renderizados sob headers de tema.
         Reutiliza embeddings ja calculados pelo ranking.
    Tests: 55 -> 74 (+6 embeddings, +6 retractions, +7 clustering).
    Dependencias: scikit-learn (ja instalada via outra dep, agora explicita).

- [x] Quick wins P8/P2/P4/P3 (2026-05-09)
    P8 — Logger nos providers: openalex/elsevier/ieee agora tem
         `logger = logging.getLogger(__name__)`. Elsevier e IEEE logam
         debug quando API key esta ausente.
    P2 — Filtros pre-busca uniformes CLI: cli._search_all agora aceita
         `sources: set | None`, replicando a logica de web._search_all.
         A flag --source da CLI agora pula providers excluidos antes da
         requisicao (economia de quota). _PROVIDER_NAMES extraido p/ const.
    P4 — Botao "Atualizar" Web: nova funcao cache.invalidate(query) -> int.
         UI tem botao "Atualizar" ao lado de "Buscar"; usa cache_invalidate
         + dispara busca imediata.
    P3 — Historico de buscas Web: nova funcao cache.list_recent_queries(limit).
         UI mostra ate 8 buscas recentes como pills clicaveis acima do
         slider. Click preenche o input e dispara rerender.
    Tests: 49 -> 55 (+6 em test_cache.py: invalidate, list_recent_queries).

- [x] Auditoria ROADMAP x codigo (2026-05-09)
    Cross-referencia de cada item [x] e [ ] do ROADMAP contra o codigo
    real em src/. Resultado: todos os 27 itens marcados como concluidos
    foram confirmados implementados (cada arquivo/funcao mencionada
    existe). Nenhum item pendente foi encontrado ja implementado.
    Discrepancias menores corrigidas neste mesmo update:
    - "46 testes" -> 49 (test count desatualizado)
    - "cache get/set" -> "cache store/get" (nome antigo)
    - Adicionado complexidade + arquivos a tocar em todos os pendentes
    - Adicionada secao ORDEM SUGERIDA DE IMPLEMENTACAO
