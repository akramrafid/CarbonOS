'use client';

import { Component } from 'react';
import i18n from '../i18n';
import { Button } from './ui/Button';

/** A view that failed says so and offers a way on. Details of the fault are shown in development only. */
export class ErrorBoundary extends Component {
  state = { error: null, reference: null, componentStack: null, copied: false };

  static getDerivedStateFromError(error) {
    return { error, reference: `ERR_${Math.random().toString(36).slice(2, 9).toUpperCase()}` };
  }

  componentDidCatch(error, info) {
    this.setState({ componentStack: info.componentStack });
    console.error('[CarbonOS] A view failed:', error, info);
  }

  handleReset = () => this.setState({ error: null, reference: null, componentStack: null, copied: false });

  handleCopyDetails = () => {
    const isProd = process.env.NODE_ENV === 'production';
    const lines = [`CarbonOS ${this.state.reference}`, new Date().toISOString(), window.location.pathname];
    if (!isProd) lines.push(navigator.userAgent, String(this.state.error), this.state.componentStack || '');
    navigator.clipboard?.writeText(lines.join('\n')).then(() => this.setState({ copied: true }), () => {});
  };

  render() {
    if (!this.state.error) return this.props.children;
    const isProd = process.env.NODE_ENV === 'production';
    const T = (key) => i18n.t(`workspace.failed.${key}`);
    return (
      <div role="alert" className="mx-auto w-full max-w-xl px-4 py-16">
        <h1 className="text-h2 font-bold text-fg-primary">{T('title')}</h1>
        <p className="mt-3 text-body text-fg-secondary">{T('body')}</p>
        <p className="mt-3 text-ui text-fg-muted">{T('reference')}: <span className="font-mono">{this.state.reference}</span></p>
        {!isProd && <pre className="mt-3 max-h-40 overflow-auto p-3 text-caption">{String(this.state.error)}</pre>}
        <div className="mt-6 flex flex-wrap gap-3">
          <Button variant="primary" onClick={this.handleReset}>{T('again')}</Button>
          <Button onClick={() => window.location.reload()}>{T('reload')}</Button>
          <Button variant="ghost" onClick={() => { window.location.href = '/'; }}>{T('home')}</Button>
          <Button variant="ghost" onClick={this.handleCopyDetails}>{T(this.state.copied ? 'copied' : 'copy')}</Button>
        </div>
      </div>
    );
  }
}

export default ErrorBoundary;
