import React, { useEffect, useRef } from 'react';
import { AlertTriangle, CheckCircle2, Info, X, XCircle } from 'lucide-react';

export type StatusVariant = 'success' | 'warning' | 'error' | 'neutral' | 'info';

export function Badge({
  text,
  variant = 'neutral',
}: {
  text: string;
  variant?: StatusVariant;
}) {
  const styles: Record<StatusVariant, { bg: string; color: string; border: string; icon?: React.ReactNode }> = {
    success: {
      bg: 'var(--ad-success-bg)',
      color: 'var(--ad-success)',
      border: '1px solid var(--ad-success)',
      icon: <CheckCircle2 size={14} aria-hidden="true" />,
    },
    warning: {
      bg: 'var(--ad-warning-bg)',
      color: 'var(--ad-warning)',
      border: '1px solid var(--ad-warning)',
      icon: <AlertTriangle size={14} aria-hidden="true" />,
    },
    error: {
      bg: 'var(--ad-error-bg)',
      color: 'var(--ad-error)',
      border: '1px solid var(--ad-error)',
      icon: <XCircle size={14} aria-hidden="true" />,
    },
    info: {
      bg: 'var(--ad-info-bg)',
      color: 'var(--ad-primary)',
      border: '1px solid var(--ad-primary)',
      icon: <Info size={14} aria-hidden="true" />,
    },
    neutral: {
      bg: 'var(--ad-surface-container)',
      color: 'var(--ad-text)',
      border: '1px solid var(--ad-border)',
    },
  };

  const current = styles[variant];
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full whitespace-nowrap shrink-0"
      style={{
        backgroundColor: current.bg,
        color: current.color,
        border: current.border,
        padding: '4px 10px',
        fontSize: '12px',
        fontWeight: 600,
        lineHeight: 1.35,
      }}
    >
      {current.icon}
      <span>{text}</span>
    </span>
  );
}

export function Alert({
  title,
  message,
  variant = 'info',
  dismissible = false,
  onDismiss,
}: {
  title: string;
  message: React.ReactNode;
  variant?: 'success' | 'warning' | 'error' | 'info';
  dismissible?: boolean;
  onDismiss?: () => void;
}) {
  const [dismissed, setDismissed] = React.useState(false);
  if (dismissed) return null;

  const config = {
    success: {
      border: 'var(--ad-success)',
      bg: 'var(--ad-success-bg)',
      icon: <CheckCircle2 size={18} aria-hidden="true" style={{ color: 'var(--ad-success)' }} />,
    },
    warning: {
      border: 'var(--ad-warning)',
      bg: 'var(--ad-warning-bg)',
      icon: <AlertTriangle size={18} aria-hidden="true" style={{ color: 'var(--ad-warning)' }} />,
    },
    error: {
      border: 'var(--ad-error)',
      bg: 'var(--ad-error-bg)',
      icon: <XCircle size={18} aria-hidden="true" style={{ color: 'var(--ad-error)' }} />,
    },
    info: {
      border: 'var(--ad-primary)',
      bg: 'var(--ad-info-bg)',
      icon: <Info size={18} aria-hidden="true" style={{ color: 'var(--ad-primary)' }} />,
    },
  }[variant];

  return (
    <div
      role={variant === 'error' ? 'alert' : 'status'}
      className="relative rounded-[10px]"
      style={{
        border: '1px solid var(--ad-border)',
        borderLeft: `4px solid ${config.border}`,
        backgroundColor: config.bg,
        padding: '14px 16px',
        color: 'var(--ad-text)',
      }}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h4 className="m-0 mb-1 flex items-center gap-2 text-[15px] font-semibold leading-[1.4]">
            {config.icon}
            <span>{title}</span>
          </h4>
          <div className="text-[14px] leading-[1.55] m-0" style={{ color: 'var(--ad-text)' }}>
            {message}
          </div>
        </div>
        {dismissible && (
          <button
            type="button"
            aria-label="Dismiss alert"
            onClick={() => {
              setDismissed(true);
              onDismiss?.();
            }}
            className="inline-flex items-center justify-center rounded-[6px] min-w-[44px] min-h-[44px] bg-transparent border-0 cursor-pointer shrink-0"
            style={{ color: 'var(--ad-text)' }}
          >
            <X size={18} aria-hidden="true" />
          </button>
        )}
      </div>
    </div>
  );
}

export function Card({
  children,
  className = '',
  interactive = false,
  status,
}: {
  children: React.ReactNode;
  className?: string;
  interactive?: boolean;
  status?: 'success' | 'warning' | 'error';
}) {
  const statusAccent =
    status === 'success'
      ? 'var(--ad-success)'
      : status === 'warning'
        ? 'var(--ad-warning)'
        : status === 'error'
          ? 'var(--ad-error)'
          : undefined;

  return (
    <div
      className={`ad-card p-5 sm:p-6 ${interactive ? 'ad-card-interactive' : ''} ${className}`}
      style={statusAccent ? { borderLeftWidth: '4px', borderLeftColor: statusAccent } : undefined}
    >
      {children}
    </div>
  );
}

export function ConfirmDialog({
  open,
  title,
  message,
  confirmLabel,
  cancelLabel = 'Cancel',
  destructive = true,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  message: string;
  confirmLabel: string;
  cancelLabel?: string;
  destructive?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  const cancelBtnRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    cancelBtnRef.current?.focus();
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onCancel();
      }
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [open, onCancel]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ backgroundColor: 'var(--ad-backdrop)' }}
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-dialog-title"
    >
      <div
        className="w-full max-w-[560px] rounded-[16px] p-6"
        style={{
          backgroundColor: 'var(--ad-surface)',
          border: '1px solid var(--ad-border)',
          boxShadow: 'var(--ad-shadow-2)',
          color: 'var(--ad-text)',
        }}
      >
        <h3 id="confirm-dialog-title" className="text-[20px] font-semibold leading-[1.3] m-0 mb-3">
          {title}
        </h3>
        <p className="text-[15px] leading-[1.55] m-0 mb-6" style={{ color: 'var(--ad-muted)' }}>
          {message}
        </p>
        <div className="flex flex-wrap items-center justify-end gap-3">
          <button
            ref={cancelBtnRef}
            type="button"
            onClick={onCancel}
            className="ad-btn ad-btn-secondary"
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className={`ad-btn ${destructive ? 'ad-btn-destructive' : 'ad-btn-primary'}`}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}

export interface HorizontalBarRow {
  label: string;
  value: number;
  displayValue?: string;
}

export function HorizontalSignedChart({
  title,
  rows,
  xAxisLabel,
  barColor = 'var(--ad-primary)',
}: {
  title: string;
  rows: HorizontalBarRow[];
  xAxisLabel: string;
  barColor?: string;
}) {
  const maxAbs = Math.max(0.01, ...rows.map((r) => Math.abs(r.value)));
  const hasNegative = rows.some((r) => r.value < 0);

  return (
    <figure className="m-0">
      <figcaption className="sr-only">{title}</figcaption>
      <div className="space-y-3" role="list" aria-label={title}>
        {rows.map((row) => {
          const pct = Math.min(100, (Math.abs(row.value) / maxAbs) * 100);
          const isNeg = row.value < 0;
          return (
            <div
              key={row.label}
              role="listitem"
              className="grid grid-cols-1 sm:grid-cols-[210px_1fr_84px] items-center gap-2.5"
            >
              <div className="text-[14px] font-medium leading-[1.35]" title={row.label}>
                {row.label}
              </div>
              {hasNegative ? (
                <div
                  className="h-4 rounded-[4px] relative flex items-center"
                  style={{
                    backgroundColor: 'var(--ad-surface-container)',
                    border: '1px solid var(--ad-border-subtle)',
                  }}
                >
                  <div
                    className="absolute top-0 bottom-0 left-1/2 w-px"
                    style={{ backgroundColor: 'var(--ad-border)' }}
                  />
                  {isNeg ? (
                    <div
                      className="h-2.5 rounded-l-[3px] absolute right-1/2"
                      style={{
                        width: `${pct / 2}%`,
                        backgroundColor: 'var(--ad-secondary)',
                      }}
                    />
                  ) : (
                    <div
                      className="h-2.5 rounded-r-[3px] absolute left-1/2"
                      style={{
                        width: `${pct / 2}%`,
                        backgroundColor: barColor,
                      }}
                    />
                  )}
                </div>
              ) : (
                <div
                  className="h-4 rounded-[4px] overflow-hidden flex items-center"
                  style={{
                    backgroundColor: 'var(--ad-surface-container)',
                    border: '1px solid var(--ad-border-subtle)',
                  }}
                >
                  <div
                    className="h-full rounded-[3px]"
                    style={{
                      width: `${pct}%`,
                      backgroundColor: barColor,
                    }}
                  />
                </div>
              )}
              <div className="text-[13px] font-mono-code tabular-nums font-semibold sm:text-right">
                {row.displayValue ?? `${row.value > 0 && hasNegative ? '+' : ''}${row.value.toFixed(4)}`}
              </div>
            </div>
          );
        })}
      </div>
      <div className="mt-3 text-[13px]" style={{ color: 'var(--ad-muted)' }}>
        {xAxisLabel}
      </div>
    </figure>
  );
}
