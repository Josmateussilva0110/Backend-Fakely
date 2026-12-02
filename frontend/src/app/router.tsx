import { createBrowserRouter } from "react-router";
import { AppLayout } from "../components/layout/AppLayout";
import { HomePage } from "../routes/HomePage";
import { NotFoundPage } from "../routes/NotFoundPage";
import { RouteError } from "../routes/RouteError";
import { ROUTES } from "../config/routes";

// A home vem no pacote inicial; as outras páginas carregam sob demanda
export const router = createBrowserRouter([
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
