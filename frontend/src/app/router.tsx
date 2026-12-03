import { createBrowserRouter, createHashRouter } from "react-router";
import { IS_DEMO } from "../config/env";
import { AppLayout } from "../components/layout/AppLayout";
import { HomePage } from "../routes/HomePage";
import { NotFoundPage } from "../routes/NotFoundPage";
import { RouteError } from "../routes/RouteError";
import { ROUTES } from "../config/routes";

// Na demonstração a página é estática (sem servidor que devolva o index.html em cada caminho): rotas depois do #
const createRouter = IS_DEMO ? createHashRouter : createBrowserRouter;

// A home vem no pacote inicial; as outras páginas carregam sob demanda
export const router = createRouter([
  {
    element: <AppLayout />,
    errorElement: <RouteError />,
    children: [
      { index: true, element: <HomePage /> },
      {
        path: ROUTES.analysisPattern,
        lazy: () => import("../routes/AnalysisPage").then((module) => ({ Component: module.AnalysisPage })),
      },
      {
        path: ROUTES.readings,
        lazy: () => import("../routes/ReadingsPage").then((module) => ({ Component: module.ReadingsPage })),
      },
      {
        path: ROUTES.achievements,
        lazy: () => import("../routes/AchievementsPage").then((module) => ({ Component: module.AchievementsPage })),
      },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
]);
