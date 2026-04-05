import React from 'react';
import { useLocation } from 'react-router-dom';
import { Search, Bell } from 'lucide-react';
import './TopBar.css';

export const TopBar: React.FC = () => {
  const location = useLocation();
  
  // Basic path to title mapping
  const getPageTitle = () => {
    switch (location.pathname) {
      case '/': return 'Dashboard';
      case '/suppliers': return 'Suppliers Directory';
      case '/risk-radar': return 'Portfolio Risk Radar';
      case '/signals': return 'Signal Feed';
      case '/compare': return 'Supplier Compare';
      case '/changes': return 'Change Detection';
      case '/assistant': return 'AI Assistant';
      case '/analyze': return 'Analyze Company';
      default:
        if (location.pathname.startsWith('/suppliers/')) return 'Supplier Details';
        return 'Overview';
    }
  };

  return (
    <header className="topbar">
      <div className="topbar-title">
        <h1>{getPageTitle()}</h1>
      </div>
      
      <div className="topbar-actions">
        <div className="search-container">
          <Search size={18} className="search-icon" />
          <input type="text" placeholder="Search suppliers, signals..." className="search-input" />
        </div>
        
        <button className="icon-btn notification-btn">
          <Bell size={20} />
          <span className="badge">3</span>
        </button>
        
        <div className="user-profile">
          <div className="avatar">JD</div>
        </div>
      </div>
    </header>
  );
};
