import { useId, useState, type ReactNode, type ButtonHTMLAttributes } from 'react';
import * as Tooltip from '@radix-ui/react-tooltip';
import { AlertCircle, ChevronDown, Inbox, RotateCcw } from 'lucide-react';
import type { AttentionKind, Confidence, InfoStatus, Provenance } from '../data/types';
import { CONFIDENCE_LABEL, INFO_STATUS_LABEL, KIND_DESCRIPTION, KIND_LABEL, PROVENANCE_DESCRIPTION, PROVENANCE_LABEL } from '../data/labels';
import { KIND_ICON, PROVENANCE_ICON } from './icons';
import { kr } from '../data/format';
import type { Figure } from '../data/types';

export function cx(...parts: (string | false | null | undefined)[]): string {
  return parts.filter(Boolean).join(' ');
}

/* ---------- Knapper ---------- */

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'ghost' | 'link';
  size?: 'sm' | 'md';
  icon?: ReactNode;
};

export function Button({ variant = 'secondary', size = 'md', icon, className, children, ...rest }: ButtonProps) {
  return (
    <button type="button" className={cx('ds-btn', `ds-btn--${variant}`, `ds-btn--${size}`, className)} {...rest}>
      {icon}
      {children}
    </button>
  );
}

/* ---------- Mærker ---------- */

/** Opmærksomhedsklasse: ikon + tekst + farve. `emphasis` bruges kun i "Håndtér først". */
export function KindTag({ kind, emphasis = false, compact = false }: { kind: AttentionKind; emphasis?: boolean; compact?: boolean }) {
  const Icon = KIND_ICON[kind];
  return (
    <span className={cx('ds-kind', `ds-kind--${kind}`, emphasis && 'ds-kind--emph', compact && 'ds-kind--compact')} title={KIND_DESCRIPTION[kind]}>
      <Icon size={compact ? 13 : 14} strokeWidth={2.2} aria-hidden />
      <span>{KIND_LABEL[kind]}</span>
    </span>
  );
}

export function ProvenanceTag({ provenance, agentLabel }: { provenance: Provenance; agentLabel?: string }) {
  const Icon = PROVENANCE_ICON[provenance];
  return (
    <Hint text={`${PROVENANCE_DESCRIPTION[provenance]}${agentLabel ? ` (${agentLabel})` : ''}`}>
      <span className={cx('ds-prov', `ds-prov--${provenance}`)} tabIndex={0}>
        <Icon size={12} aria-hidden />
        {PROVENANCE_LABEL[provenance]}
      </span>
    </Hint>
  );
}

/** Belæg som tre trin. Tekst følger altid med, så formen ikke står alene. */
export function ConfidenceMark({ confidence }: { confidence: Confidence }) {
  const level = confidence === 'sufficient' ? 3 : confidence === 'conditional' ? 2 : 1;
  return (
    <span className={cx('ds-conf', `ds-conf--${confidence}`)}>
      <span className="ds-conf__bars" aria-hidden>
        {[1, 2, 3].map((i) => (
          <span key={i} className={cx('ds-conf__bar', i <= level && 'is-on')} />
        ))}
      </span>
      {CONFIDENCE_LABEL[confidence]}
    </span>
  );
}

/** Datastatus pr. oplysning. Form + tekst: fyldt, halv, stiplet, ruder. */
export function InfoStatusMark({ status, withLabel = true }: { status: InfoStatus | 'partial'; withLabel?: boolean }) {
  const label = status === 'partial' ? 'Ufuldstændig' : INFO_STATUS_LABEL[status];
  return (
    <span className={cx('ds-st', `ds-st--${status}`)} title={label}>
      <span className="ds-st__shape" aria-hidden />
      {withLabel ? label : <span className="sr-only">{label}</span>}
    </span>
  );
}

export function Tag({ children, tone = 'neutral' }: { children: ReactNode; tone?: 'neutral' | 'strong' | 'accent' }) {
  return <span className={cx('ds-tag', `ds-tag--${tone}`)}>{children}</span>;
}

export function Kbd({ children }: { children: ReactNode }) {
  return <kbd className="ds-kbd">{children}</kbd>;
}

/* ---------- Tooltip ---------- */

export function Hint({ text, children }: { text: string; children: ReactNode }) {
  return (
    <Tooltip.Root delayDuration={300}>
      <Tooltip.Trigger asChild>{children}</Tooltip.Trigger>
      <Tooltip.Portal>
        <Tooltip.Content className="ds-tooltip" sideOffset={6} collisionPadding={8}>
          {text}
        </Tooltip.Content>
      </Tooltip.Portal>
    </Tooltip.Root>
  );
}

/* ---------- Segmenteret kontrol ---------- */

export function Segmented<T extends string>({
  label,
  value,
  options,
  onChange,
  size = 'md',
}: {
  label: string;
  value: T;
  options: { value: T; label: ReactNode; count?: number }[];
  onChange: (v: T) => void;
  size?: 'sm' | 'md';
}) {
  return (
    <div className={cx('ds-seg', `ds-seg--${size}`)} role="radiogroup" aria-label={label}>
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          role="radio"
          aria-checked={o.value === value}
          className={cx('ds-seg__opt', o.value === value && 'is-on')}
          onClick={() => onChange(o.value)}
        >
          {o.label}
          {o.count !== undefined && <span className="ds-seg__count num">{o.count}</span>}
        </button>
      ))}
    </div>
  );
}

/* ---------- Fold ud ---------- */

export function Disclosure({
  summary,
  children,
  defaultOpen = false,
  className,
}: {
  summary: ReactNode;
  children: ReactNode;
  defaultOpen?: boolean;
  className?: string;
}) {
  const [open, setOpen] = useState(defaultOpen);
  const id = useId();
  return (
    <div className={cx('ds-disc', open && 'is-open', className)}>
      <button type="button" className="ds-disc__btn" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>
        <ChevronDown size={14} className="ds-disc__chev" aria-hidden />
        {summary}
      </button>
      <div id={id} className="ds-disc__body" hidden={!open}>
        {open && children}
      </div>
    </div>
  );
}

/* ---------- Tilstande ---------- */

export function EmptyState({ title, children, icon }: { title: string; children?: ReactNode; icon?: ReactNode }) {
  return (
    <div className="ds-empty" role="status">
      <span className="ds-empty__icon" aria-hidden>
        {icon ?? <Inbox size={20} />}
      </span>
      <p className="ds-empty__title">{title}</p>
      {children && <div className="ds-empty__body">{children}</div>}
    </div>
  );
}

export function ErrorState({ title, detail, onRetry }: { title: string; detail?: string; onRetry?: () => void }) {
  return (
    <div className="ds-error" role="alert">
      <AlertCircle size={18} aria-hidden />
      <div>
        <p className="ds-error__title">{title}</p>
        {detail && <p className="ds-error__detail">{detail}</p>}
        {onRetry && (
          <Button size="sm" icon={<RotateCcw size={14} aria-hidden />} onClick={onRetry}>
            Prøv igen
          </Button>
        )}
      </div>
    </div>
  );
}

export function Skeleton({ lines = 3, label = 'Indlæser kundens materiale' }: { lines?: number; label?: string }) {
  return (
    <div className="ds-skel" role="status" aria-live="polite">
      <span className="sr-only">{label}</span>
      {Array.from({ length: lines }, (_, i) => (
        <span key={i} className="ds-skel__line" style={{ width: `${92 - i * 14}%` }} aria-hidden />
      ))}
    </div>
  );
}

/* ---------- Nøgletal ---------- */

const UNIT_SUFFIX: Record<Figure['unit'], string> = { kr: 'kr.', 'kr/md': 'kr./md.', 'kr/år': 'kr./år', pct: '%' };
const ORIGIN_LABEL: Record<Figure['origin'], string> = {
  information: 'Oplysning',
  motor: 'Motorberegnet',
  sum: 'Sum af registrerede poster',
};

export function KeyFigure({ figure, size = 'md', onExplain }: { figure: Figure; size?: 'sm' | 'md' | 'lg'; onExplain?: () => void }) {
  const value = figure.value === null ? 'Ukendt' : kr(figure.value, UNIT_SUFFIX[figure.unit]);
  return (
    <div className={cx('ds-fig', `ds-fig--${size}`, figure.value === null && 'is-unknown')}>
      <span className="ds-fig__label">{figure.label}</span>
      <span className="ds-fig__value num">{value}</span>
      <span className="ds-fig__meta">
        <InfoStatusMark status={figure.status} withLabel={false} />
        {figure.origin === 'motor' ? 'Motorberegnet' : figure.note ?? ORIGIN_LABEL[figure.origin]}
        {onExplain && (
          <button type="button" className="ds-linkbtn" onClick={onExplain}>
            Se hvorfor
          </button>
        )}
      </span>
    </div>
  );
}

export function SectionTitle({ children, hint, count, id }: { children: ReactNode; hint?: string; count?: number; id?: string }) {
  return (
    <div className="ds-sectitle">
      <h2 id={id}>
        {children}
        {count !== undefined && <span className="ds-sectitle__count num">{count}</span>}
      </h2>
      {hint && <p>{hint}</p>}
    </div>
  );
}
