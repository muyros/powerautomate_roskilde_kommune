import { NavLink } from "react-router-dom";

function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-title">Power Automate Overview</div>
      <ul className="sidebar-nav">
        <li>
          <NavLink
            to="/process-overview"
            className={({ isActive }) => (isActive ? "active" : "")}
          >
            Process Overview
          </NavLink>
        </li>
        <li>
          <NavLink
            to="/flow-health"
            className={({ isActive }) => (isActive ? "active" : "")}
          >
            Flow Health
          </NavLink>
        </li>
        <li>
          <NavLink
            to="/dependencies"
            className={({ isActive }) =>
              `disabled ${isActive ? "active" : ""}`
            }
          >
            Dependencies
          </NavLink>
        </li>
        <li>
          <NavLink
            to="/connections"
            className={({ isActive }) =>
              `disabled ${isActive ? "active" : ""}`
            }
          >
            Connections
          </NavLink>
        </li>
      </ul>
    </aside>
  );
}

export default Sidebar;
