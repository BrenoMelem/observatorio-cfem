import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";

const HomePage = lazy(() => import("../Pages/Home/HomePage").then((m) => ({ default: m.HomePage })));
const DimensaoPage = lazy(() =>
  import("../Pages/Dimensao/DimensaoPage").then((m) => ({ default: m.DimensaoPage })),
);

function RedirectComQuery({ para }: { para: string }) {
  const { search, hash } = useLocation();
  return <Navigate to={`${para}${search}${hash}`} replace />;
}

function RedirectDimensaoLegada() {
  const { id } = useParams();
  const { search } = useLocation();
  const destino =
    id === "social" || id === "economica" || id === "ambiental" || id === "institucional"
      ? `/dimensao-${id}${search}`
      : "/";
  return <Navigate to={destino} replace />;
}

export function AppRoutes() {
  return (
    <BrowserRouter>
      <Suspense fallback={<div style={{ padding: "32px", fontFamily: "sans-serif" }}>Carregando…</div>}>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/dimensao-social" element={<DimensaoPage key="social" dimensaoId="social" />} />
          <Route path="/dimensao-economica" element={<DimensaoPage key="economica" dimensaoId="economica" />} />
          <Route path="/dimensao-ambiental" element={<DimensaoPage key="ambiental" dimensaoId="ambiental" />} />
          <Route
            path="/dimensao-institucional"
            element={<DimensaoPage key="institucional" dimensaoId="institucional" />}
          />

          {/* Compatibilidade com URLs .html originais e rota anterior */}
          <Route path="/index.html" element={<RedirectComQuery para="/" />} />
          <Route path="/dimensao-social.html" element={<RedirectComQuery para="/dimensao-social" />} />
          <Route path="/dimensao-economica.html" element={<RedirectComQuery para="/dimensao-economica" />} />
          <Route path="/dimensao-ambiental.html" element={<RedirectComQuery para="/dimensao-ambiental" />} />
          <Route path="/dimensao-institucional.html" element={<RedirectComQuery para="/dimensao-institucional" />} />
          <Route path="/dimensoes/:id" element={<RedirectDimensaoLegada />} />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
