import React from 'react';

function renderNode(node, idx) {
  if (typeof node === 'string') {
    return <path key={idx} d={node} />;
  }
  if (Array.isArray(node)) {
    if (typeof node[1] === 'number') {
      return <path key={idx} d={node[0]} opacity={node[1]} />;
    }
    const [Tag, props] = node;
    return <Tag key={idx} {...props} />;
  }
  return null;
}

/**
 * Low-level single-weight Phosphor SVG renderer shared by all tree-shakeable icon components.
 */
export function PhosphorSvg({
  nodes,
  size,
  color = 'currentColor',
  mirrored = false,
  alt,
  children,
  strokeWidth: _strokeWidth,
  absoluteStrokeWidth: _absoluteStrokeWidth,
  weight: _weight,
  className = '',
  ...rest
}) {
  if (!nodes) return null;
  const dim = size != null ? size : '1em';
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width={dim}
      height={dim}
      fill={color}
      viewBox="0 0 256 256"
      transform={mirrored ? 'scale(-1, 1)' : undefined}
      aria-hidden={rest['aria-label'] ? undefined : true}
      className={`shrink-0 ${className}`.trim()}
      {...rest}
    >
      {Boolean(alt) && <title>{alt}</title>}
      {children}
      {nodes.map(renderNode)}
    </svg>
  );
}

/**
 * Pure factory binding a single icon's precompiled SVG node list to a React component.
 * Callers annotate calls with `/*#__PURE__*\/` so bundlers tree-shake unused icons per route.
 */
export function createPathIcon(nodes, displayName) {
  function BoundIcon(props) {
    return <PhosphorSvg nodes={nodes} {...props} />;
  }
  BoundIcon.displayName = displayName || 'PhosphorIcon';
  return BoundIcon;
}
