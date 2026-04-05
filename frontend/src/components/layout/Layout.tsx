import React from 'react';
import { Sidebar } from './Sidebar';
import { TopBar } from './TopBar';
import { AssistantPopup } from '../assistant/AssistantPopup';
import './Layout.css';

interface LayoutProps {
  children: React.ReactNode;
}

export const Layout: React.FC<LayoutProps> = ({ children }) => {
  return (
    <div className="layout-container">
      <Sidebar />
      <div className="layout-main">
        <TopBar />
        <main className="layout-content">
          {children}
        </main>
      </div>
      {/* AI assistant popup — globally accessible from every page */}
      <AssistantPopup />
    </div>
  );
};

