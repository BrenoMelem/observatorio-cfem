import type { RespostaDimensao } from "../../Types/api";
import { formatarDataPtBr, formatarTextoParaLeitor, nomeIndicadorParaLeitor } from "../../Utils/textoLeitor";
import "./StatusApiDimensao.css";

interface StatusApiDimensaoProps {
  carregando: boolean;
  erro: string | null;
  resposta: RespostaDimensao | null;
}

export function StatusApiDimensao({ carregando, erro, resposta }: StatusApiDimensaoProps) {
  if (carregando) {
    return (
      <div className="status-api" role="status" aria-live="polite">
        <span className="status-api-ponto carregando" aria-hidden="true" />
        <span>Carregando dados oficiais…</span>
      </div>
    );
  }

  if (erro || !resposta) {
    return (
      <div className="status-api status-api-offline" role="status">
        <span className="status-api-ponto offline" aria-hidden="true" />
        <span>
          <b>Dados de demonstração:</b> os dados atualizados não puderam ser carregados no momento; os gráficos mostram
          valores de demonstração.
        </span>
      </div>
    );
  }

  const publicados = resposta.status.filter((s) => s.situacao === "publicado");
  const semDado = resposta.status.filter((s) => s.situacao === "sem_dado_validado");
  const temProvisorio = resposta.dados.some((o) => o.estado_validacao === "provisório");
  const ultimaAtualizacao = publicados
    .map((s) => s.atualizado_em)
    .filter((d): d is string => Boolean(d))
    .sort()
    .pop();
  const dataAtualizacao = formatarDataPtBr(ultimaAtualizacao);

  return (
    <details className="status-api status-api-online">
      <summary className="status-api-resumo">
        <span className="status-api-ponto online" aria-hidden="true" />
        <span>
          <b>Dados oficiais conferidos</b> · {publicados.length} de {resposta.status.length} indicadores disponíveis
          {dataAtualizacao ? ` · atualizado em ${dataAtualizacao}` : ""}
          {temProvisorio ? " · inclui períodos provisórios" : ""}
        </span>
        <span className="status-api-acao">Ver situação dos dados e avisos</span>
      </summary>

      <div className="status-api-corpo">
        {resposta.notas.length > 0 && (
          <div className="status-api-bloco">
            <h4>Notas de leitura</h4>
            <ul>
              {resposta.notas.map((nota, idx) => (
                <li key={idx}>{formatarTextoParaLeitor(nota)}</li>
              ))}
            </ul>
          </div>
        )}

        {resposta.lacunas.length > 0 && (
          <div className="status-api-bloco">
            <h4>Temas ainda sem publicação oficial</h4>
            <ul>
              {resposta.lacunas.map((lacuna, idx) => (
                <li key={idx}>{formatarTextoParaLeitor(lacuna)}</li>
              ))}
            </ul>
          </div>
        )}

        <div className="status-api-bloco">
          <h4>Situação por indicador ({resposta.status.length})</h4>
          <ul className="status-api-lista-ind">
            {publicados.map((s) => {
              const dt = formatarDataPtBr(s.atualizado_em);
              return (
                <li key={s.indicador}>
                  <span className="selo real">Publicado</span> <b>{nomeIndicadorParaLeitor(s.indicador)}</b>
                  {s.ano_referencia ? ` · até ${s.ano_referencia}` : ""}
                  {dt ? ` · atualizado em ${dt}` : ""}
                </li>
              );
            })}
            {semDado.map((s) => (
              <li key={s.indicador}>
                <span className="selo ficticio">Ainda não publicado</span> <b>{nomeIndicadorParaLeitor(s.indicador)}</b>
                {s.motivo ? ` — ${formatarTextoParaLeitor(s.motivo)}` : ""}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </details>
  );
}
