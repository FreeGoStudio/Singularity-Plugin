export default { stories: ['../src/**/*.stories.js'], framework: '@storybook/html-vite', addons: ['@storybook/addon-docs', '@storybook/addon-mcp'],
  core: { disableTelemetry: true }, async viteFinal(config) { return { ...config, base: './' }; } };
