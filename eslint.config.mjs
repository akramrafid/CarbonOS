import nextCoreWebVitals from 'eslint-config-next/core-web-vitals';

const eslintConfig = [
  {
    ignores: [
      '.next/**',
      '.next-e2e/**',
      'node_modules/**',
      '.venv/**',
      'backend/**',
      'inference/**',
      'docs/**',
      'qa/**',
      'qa-screenshots/**',
      'scratch/**',
      'public/**',
      'tests/**',
      'scripts/**',
      'orchestrator/**',
      'src/components/ui/solarIcons.generated.js',
    ],
  },
  ...nextCoreWebVitals,
  {
    files: ['src/**/*.{js,jsx,mjs,ts,tsx}'],
    rules: {
      // Standard correctness rules stay strict errors (rules-of-hooks, jsx-no-undef, etc.)
      'no-unused-vars': [
        'warn',
        {
          argsIgnorePattern: '^_',
          varsIgnorePattern: '^_',
          caughtErrorsIgnorePattern: '^_',
        },
      ],
      'react/no-unescaped-entities': 'warn',
      '@next/next/no-img-element': 'warn',
      // React 19 Compiler rules tracked as visible warnings (never disabled) for Phase 01B/01C burn-down
      'react-hooks/set-state-in-effect': 'warn',
      'react-hooks/immutability': 'warn',
      'react-hooks/refs': 'warn',
      'react-hooks/purity': 'warn',
    },
  },
];

export default eslintConfig;
