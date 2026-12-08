/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}

declare module "plotly.js-dist-min" {
  import type * as PlotlyTypes from "plotly.js";
  export * from "plotly.js";
  const Plotly: typeof PlotlyTypes;
  export default Plotly;
}
