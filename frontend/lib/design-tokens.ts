/**
 * SPDR Design System Tokens
 * Centralized design values for consistent styling across the application
 */

export const colors = {
  primary: '#FF6B6B',
  secondary: '#4ECDC4',
  accent: '#45B7D1',
  dark: '#2C3E50',
  light: '#F8F9FA',
  text: '#333333',
  white: '#FFFFFF',

  // Semantic colors
  success: '#4ECDC4',
  danger: '#FF6B6B',
  warning: '#FFD93D',
  info: '#45B7D1',

  // Neutral grays
  gray: {
    50: '#F8F9FA',
    100: '#F1F3F5',
    200: '#E9ECEF',
    300: '#DEE2E6',
    400: '#CED4DA',
    500: '#ADB5BD',
    600: '#6C757D',
    700: '#495057',
    800: '#343A40',
    900: '#212529',
  }
} as const;

export const gradients = {
  primary: 'linear-gradient(135deg, #FF6B6B, #4ECDC4, #45B7D1)',
  primaryLight: 'linear-gradient(135deg, rgba(255, 107, 107, 0.8), rgba(78, 205, 196, 0.8), rgba(69, 183, 209, 0.8))',
  coral: 'linear-gradient(135deg, #FF6B6B, #FF8E8E)',
  teal: 'linear-gradient(135deg, #4ECDC4, #45B7D1)',
  background: 'radial-gradient(ellipse at top left, rgba(255, 107, 107, 0.05) 0%, transparent 50%), radial-gradient(ellipse at bottom right, rgba(78, 205, 196, 0.05) 0%, transparent 50%)',
} as const;

export const typography = {
  fontFamily: {
    primary: "'Poppins', -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif",
  },
  fontSize: {
    xs: '0.75rem',      // 12px
    sm: '0.85rem',      // 13.6px
    base: '1rem',       // 16px
    lg: '1.125rem',     // 18px
    xl: '1.25rem',      // 20px
    '2xl': '1.5rem',    // 24px
    '3xl': '1.875rem',  // 30px
    '4xl': '2rem',      // 32px
    '5xl': '2.5rem',    // 40px
  },
  fontWeight: {
    light: 300,
    normal: 400,
    medium: 500,
    semibold: 600,
    bold: 700,
  },
  lineHeight: {
    tight: 1.2,
    normal: 1.5,
    relaxed: 1.75,
  },
} as const;

export const spacing = {
  xs: '0.25rem',    // 4px
  sm: '0.5rem',     // 8px
  md: '1rem',       // 16px
  lg: '1.5rem',     // 24px
  xl: '2rem',       // 32px
  '2xl': '3rem',    // 48px
  '3xl': '4rem',    // 64px
  '4xl': '6rem',    // 96px
  '5xl': '8rem',    // 128px
} as const;

export const borderRadius = {
  sm: '0.375rem',   // 6px
  md: '0.625rem',   // 10px
  lg: '0.9375rem',  // 15px
  xl: '1.25rem',    // 20px
  pill: '1.875rem', // 30px
  full: '9999px',
} as const;

export const shadows = {
  sm: '0 1px 2px 0 rgba(0, 0, 0, 0.05)',
  md: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
  lg: '0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05)',
  xl: '0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04)',
  card: '0 4px 12px rgba(0, 0, 0, 0.08)',
  cardHover: '0 8px 24px rgba(0, 0, 0, 0.12)',
  glass: '0 8px 32px rgba(0, 0, 0, 0.1)',
  floating: '0 10px 40px rgba(0, 0, 0, 0.15)',
  glow: {
    primary: '0 0 20px rgba(255, 107, 107, 0.3)',
    secondary: '0 0 20px rgba(78, 205, 196, 0.3)',
    accent: '0 0 20px rgba(69, 183, 209, 0.3)',
  },
} as const;

export const animation = {
  duration: {
    fast: '150ms',
    normal: '250ms',
    slow: '350ms',
  },
  timing: {
    easeIn: 'cubic-bezier(0.4, 0, 1, 1)',
    easeOut: 'cubic-bezier(0, 0, 0.2, 1)',
    easeInOut: 'cubic-bezier(0.4, 0, 0.2, 1)',
    bounce: 'cubic-bezier(0.68, -0.55, 0.265, 1.55)',
  },
} as const;

export const layout = {
  maxWidth: '1200px',
  sectionPadding: {
    vertical: '6rem',
    horizontal: '2rem',
  },
  gridGap: '2rem',
  cardGap: '1.5rem',
} as const;

export const breakpoints = {
  sm: '640px',
  md: '768px',
  lg: '1024px',
  xl: '1280px',
  '2xl': '1536px',
} as const;

export const zIndex = {
  base: 0,
  dropdown: 1000,
  sticky: 1020,
  fixed: 1030,
  modalBackdrop: 1040,
  modal: 1050,
  popover: 1060,
  tooltip: 1070,
} as const;
