import React from 'react';
import { NavLink } from 'react-router-dom';
import { Home, Building, Search, Scale, Shield, Zap, GitCompare, MessageSquare, Settings, Moon, Sun } from 'lucide-react';
import { useTheme } from '../../theme/ThemeContext';
import './Sidebar.css';

export const Sidebar: React.FC = () => {
  const { mode, toggleTheme } = useTheme();

  const navItems = [
    { name: 'Dashboard', path: '/', icon: <Home size={20} /> },
    { name: 'Suppliers', path: '/suppliers', icon: <Building size={20} /> },
    { name: 'Analyze Company', path: '/analyze', icon: <Search size={20} /> },
    { name: 'Compare', path: '/compare', icon: <Scale size={20} /> },
    { name: 'Risk Radar', path: '/risk-radar', icon: <Shield size={20} /> },
    { name: 'Signals', path: '/signals', icon: <Zap size={20} /> },
    { name: 'Changes', path: '/changes', icon: <GitCompare size={20} /> },
    { name: 'AI Assistant', path: '/assistant', icon: <MessageSquare size={20} /> },
  ];

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <div className="logo-icon"></div>
        <span className="logo-text">NormalizeFS</span>
      </div>
      
      <nav className="sidebar-nav">
        {navItems.map(item => (
          <NavLink 
            key={item.path} 
            to={item.path} 
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            {item.icon}
            <span className="nav-label">{item.name}</span>
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer">
        <button className="nav-item theme-toggle" onClick={toggleTheme}>
          {mode === 'light' ? <Moon size={20} /> : <Sun size={20} />}
          <span className="nav-label">{mode === 'light' ? 'Dark Mode' : 'Light Mode'}</span>
        </button>
        <div className="nav-item">
          <Settings size={20} />
          <span className="nav-label">Settings</span>
        </div>
      </div>
    </aside>
  );
};
