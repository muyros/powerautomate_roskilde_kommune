import { Routes, Route, Navigate } from "react-router-dom";
import Layout from "./components/Layout";
import ProcessOverview from "./pages/ProcessOverview";
import FlowHealth from "./pages/FlowHealth";
import DependenciesOverview from "./pages/DependenciesOverview";
import ConnectionsOverview from "./pages/ConnectionsOverview";

function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Navigate to="/process-overview" replace />} />
        <Route path="/process-overview" element={<ProcessOverview />} />
        <Route path="/flow-health" element={<FlowHealth />} />
        <Route path="/dependencies" element={<DependenciesOverview />} />
        <Route path="/connections" element={<ConnectionsOverview />} />
      </Route>
    </Routes>
  );
}

export default App;
