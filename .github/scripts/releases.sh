# Lê todas as páginas uma vez por job. Uma fonte antiga pode estar além das
# primeiras páginas se as demais publicam com mais frequência.
carregar_releases() {
  RELEASES="$RUNNER_TEMP/releases-observatorio.jsonl"
  gh api --paginate "repos/$GITHUB_REPOSITORY/releases?per_page=100" \
    --jq '.[] | select(.draft | not) | {tag: .tag_name, notas: (.body // ""), arquivos: [.assets[].name]} | @json' \
    > "$RELEASES"
}

ultima_release() {
  local familia=$1
  jq -rs --arg familia "$familia" '
    map(select(.tag | test("^" + $familia + "-[0-9]{4}-[0-9]{2}-[0-9]{2}-[0-9]{4}(-[0-9]{2})?$"))) | max_by(.tag) |
    .tag // empty
  ' "$RELEASES"
}

edicao_anm_da_parcial() {
  local parcial=$1
  jq -rs --arg parcial "$parcial" '
    first(.[] | select(.tag == $parcial) | .notas | split("\n")[] |
      capture("^- Edição da ANM: (?<tag>anm-[0-9]{4}-[0-9]{2}-[0-9]{2}-[0-9]{4})\\r?$").tag) // empty
  ' "$RELEASES"
}

sha_no_manifesto_anm() {
  local manifesto=$1 edicao=$2 arquivo=$3
  jq -r --arg edicao "$edicao" --arg arquivo "$arquivo" '
    last(.[] | select(.release == $edicao)) | .arquivos[$arquivo].sha256 // empty
  ' "$manifesto"
}

parciais_da_montagem() {
  local pacote=$1
  jq -rs --arg pacote "$pacote" '
    first(.[] | select(.tag == $pacote and (.arquivos | index("publicado.tar.gz"))) |
      .notas | split("\n")[] | select(startswith("- Pacotes parciais: ")) |
      ltrimstr("- Pacotes parciais: ") | rtrimstr("\r")) // empty
  ' "$RELEASES"
}
