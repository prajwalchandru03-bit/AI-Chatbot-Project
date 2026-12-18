import React, { createContext, useContext, useState, useEffect } from 'react';

const ThemeContext = createContext(null);

export const ThemeProvider = ({ children }) => {
  const [isDark, setIsDark] = useState(() => localStorage.getItem('fitguide_theme') === 'dark');
  const [isElderMode, setIsElderMode] = useState(() => localStorage.getItem('fitguide_elder') === 'true');

  useEffect(() => {
    const root = document.documentElement;
    if (isDark) {
      root.classList.add('dark');
      localStorage.setItem('fitguide_theme', 'dark');
    } else {
      root.classList.remove('dark');
      localStorage.setItem('fitguide_theme', 'light');
    }
  }, [isDark]);

  useEffect(() => {
    if (isElderMode) {
      document.body.classList.add('elder-mode');
      localStorage.setItem('fitguide_elder', 'true');
    } else {
      document.body.classList.remove('elder-mode');
      localStorage.setItem('fitguide_elder', 'false');
    }
  }, [isElderMode]);

  const toggleDark = () => setIsDark(prev => !prev);
  const toggleElderMode = () => setIsElderMode(prev => !prev);

  return (
    <ThemeContext.Provider value={{ isDark, isElderMode, toggleDark, toggleElderMode }}>
      {children}
    </ThemeContext.Provider>
  );
};

export const useTheme = () => useContext(ThemeContext);
