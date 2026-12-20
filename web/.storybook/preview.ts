import type { Preview } from '@storybook/svelte-vite';
import '../src/styles/theme.css';
import './preview.css';

const BOUNDLESS_VIEWPORTS = {
  smallPhone: {
    name: 'Small Phone (320px)',
    styles: { width: '320px', height: '740px' },
    type: 'mobile',
  },
  iphone: {
    name: 'iPhone (390px)',
    styles: { width: '390px', height: '844px' },
    type: 'mobile',
  },
  tablet: {
    name: 'Tablet (768px)',
    styles: { width: '768px', height: '1024px' },
    type: 'tablet',
  },
  desktop: {
    name: 'Desktop (1280px)',
    styles: { width: '1280px', height: '900px' },
    type: 'desktop',
  },
  wideSpread: {
    name: 'Wide Spread (1440px)',
    styles: { width: '1440px', height: '960px' },
    type: 'desktop',
  },
} as const;

function applyBoundlessTheme(rawTheme: string | undefined): void {
  const theme = rawTheme === 'light' ? 'light' : 'dark';
  if (typeof document !== 'undefined') {
    document.documentElement.dataset['theme'] = theme;
    document.documentElement.dataset['themeMode'] = theme;
    document.documentElement.style.colorScheme = theme;
  }
}

const preview: Preview = {
  initialGlobals: {
    theme: 'dark',
  },
  globalTypes: {
    theme: {
      name: 'Theme',
      description: 'Boundless surface theme (Obsidian Dark default / Crisp Light)',
      toolbar: {
        title: 'Theme',
        icon: 'mirror',
        items: [
          { value: 'dark', title: 'Obsidian Dark', right: 'Default' },
          { value: 'light', title: 'Crisp Light', right: 'Paper' },
        ],
        dynamicTitle: true,
      },
    },
  },
  parameters: {
    layout: 'padded',
    backgrounds: { disable: true },
    viewport: {
      options: BOUNDLESS_VIEWPORTS,
    },
    controls: {
      matchers: {
        color: /(background|color)$/i,
        date: /Date$/i,
      },
    },
  },
  decorators: [
    (Story, context) => {
      const selected = context.globals['theme'];
      applyBoundlessTheme(selected === 'light' ? 'light' : 'dark');
      return Story();
    },
  ],
};

export default preview;
