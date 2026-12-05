import { useLayoutEffect } from "react";

/**
 * Injeta um CSS (importado com `?inline`) enquanto o componente estiver montado e o remove ao sair.
 * As páginas do protótipo original têm cada uma a sua própria `<style>` com regras globais
 * (`*`, `body`, `.chip`, `.selo`…) que conflitam entre si; assim o CSS original continua
 * exatamente igual, sem reescrever seletores.
 */
export function useEstilo(css: string, id: string): void {
  useLayoutEffect(() => {
    const el = document.createElement("style");
    el.setAttribute("data-estilo", id);
    el.textContent = css;
    document.head.appendChild(el);
    return () => {
      el.remove();
    };
  }, [css, id]);
}

/** Define o título da aba e a meta description da página (como no <head> do HTML original). */
export function useCabecalho(titulo: string, descricao: string): void {
  useLayoutEffect(() => {
    const tituloAnterior = document.title;
    document.title = titulo;
    let meta = document.querySelector<HTMLMetaElement>('meta[name="description"]');
    const criada = !meta;
    if (!meta) {
      meta = document.createElement("meta");
      meta.name = "description";
      document.head.appendChild(meta);
    }
    const descricaoAnterior = meta.content;
    meta.content = descricao;
    return () => {
      document.title = tituloAnterior;
      if (criada) meta?.remove();
      else if (meta) meta.content = descricaoAnterior;
    };
  }, [titulo, descricao]);
}
