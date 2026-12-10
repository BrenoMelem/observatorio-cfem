import type { RespostaDimensao } from "../../Types/api";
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
        <span>Consultando camada publicada da API…</span>
      </div>
    );
  }

  if (erro || !resposta) {
    return (
      <div className="status-api status-api-offline" role="status">
        <span className="status-api-ponto offline" aria-hidden="true" />
        <span>
          <b>API indisponível:</b> exibindo dados de protótipo ({erro ?? "sem resposta do backend"}). Nenhum gráfico recebe selo de dado real sem resposta validada da API.
        </span>
      </div>
    );
  }

  const publicados = resposta.status.filter((s) => s.situacao === "publicado");
  const semDado = resposta.status.filter((s) => s.situacao === "sem_dado_validado");
  const temProvisorio = resposta.dados.some((o) => o.estado_validacao === "provisório");

  return (
    <details className="status-api status-api-online">
      <summary className="status-api-resumo">
        <span className="status-api-ponto online" aria-hidden="true" />
        <span>
          <b>API conectada</b> · {publicados.length} de {resposta.status.length} indicadores publicados
          {temProvisorio ? " · contém dados provisórios no ano em aberto" : ""}
          {resposta.versao_dados ? ` · versão ${resposta.versao_dados.slice(0, 8)}` : ""}
        </span>
        <span className="status-api-acao">Ver situação, notas e lacunas</span>
      </summary>

      <div className="status-api-corpo">
        {resposta.notas.length > 0 && (
          <div className="status-api-bloco">
            <h4>Notas de leitura da API</h4>
            <ul>
              {resposta.notas.map((nota, idx) => (
                <li key={idx}>{nota}</li>
              ))}
            </ul>
          </div>
        )}

        {resposta.lacunas.length > 0 && (
          <div className="status-api-bloco">
            <h4>Lacunas nesta dimensão</h4>
            <ul>
              {resposta.lacunas.map((lacuna, idx) => (
                <li key={idx}>{lacuna}</li>
              ))}
            </ul>
          </div>
        )}

        <div className="status-api-bloco">
          <h4>Situação dos indicadores ({resposta.status.length})</h4>
          <ul className="status-api-lista-ind">
            {publicados.map((s) => (
              <li key={s.indicador}>
                <span className="selo real">Publicado</span> <code>{s.indicador}</code>
                {s.ano_referencia ? ` · ref. ${s.ano_referencia}` : ""}
                {s.atualizado_em ? ` · atualizado em ${s.atualizado_em.slice(0, 10)}` : ""}
              </li>
            ))}
            {semDado.map((s) => (
              <li key={s.indicador}>
                <span className="selo ficticio">Sem dado validado</span> <code>{s.indicador}</code>
                {s.motivo ? ` — ${s.motivo}` : ""}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </details>
  );
}
