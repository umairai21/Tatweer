import { Suspense, lazy } from "react";
import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { Loading } from "./components/ui";
import Home from "./pages/Home";
import SignUp from "./pages/SignUp";
import Today from "./pages/Today";

// Loaded on demand: keeps the Today screen fast on phones (the chart library is large).
const Salinity = lazy(() => import("./pages/Salinity"));
const Results = lazy(() => import("./pages/Results"));
const Dates = lazy(() => import("./pages/Dates"));
const Pickup = lazy(() => import("./pages/Pickup"));
const Team = lazy(() => import("./pages/Team"));
const MyData = lazy(() => import("./pages/MyData"));
const Privacy = lazy(() => import("./pages/Privacy"));

export default function App() {
  return (
    <Suspense fallback={<Loading />}>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="signup" element={<SignUp />} />
          <Route path="f/:token" element={<Today />} />
          <Route path="f/:token/salinity" element={<Salinity />} />
          <Route path="f/:token/results" element={<Results />} />
          <Route path="f/:token/data" element={<MyData />} />
          <Route path="f/:token/dates" element={<Dates />} />
          <Route path="f/:token/pickup" element={<Pickup />} />
          <Route path="team" element={<Team />} />
          <Route path="privacy" element={<Privacy />} />
          <Route path="*" element={<Home notFound />} />
        </Route>
      </Routes>
    </Suspense>
  );
}
