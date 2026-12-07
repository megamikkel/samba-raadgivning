import * as Dialog from '@radix-ui/react-dialog';
import { X } from 'lucide-react';
import { useEffect, useRef, type ReactNode } from 'react';

/**
 * Sidepanel (sheet) til "Se hvorfor" og detaljer. Modal med fokusfælde,
 * Esc lukker, fokus vender tilbage til den knap, der åbnede panelet.
 */
export function SidePanel({
  open,
  onOpenChange,
  title,
  subtitle,
  children,
  width = 560,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  subtitle?: ReactNode;
  children: ReactNode;
  width?: number;
}) {
  // Fokus vender tilbage til det element, der åbnede panelet (også når panelet er styret uden Trigger).
  const opener = useRef<HTMLElement | null>(null);
  const wasOpen = useRef(false);
  if (open && !wasOpen.current && typeof document !== 'undefined') opener.current = document.activeElement as HTMLElement | null;
  useEffect(() => {
    wasOpen.current = open;
  }, [open]);
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="ds-sheet__overlay" />
        <Dialog.Content className="ds-sheet" style={{ width: `min(${width}px, 100vw)` }} aria-describedby={undefined}
          onCloseAutoFocus={(e) => {
            if (opener.current && document.contains(opener.current)) {
              e.preventDefault();
              opener.current.focus();
            }
          }}
        >
          <header className="ds-sheet__head">
            <div>
              <Dialog.Title className="ds-sheet__title">{title}</Dialog.Title>
              {subtitle && <div className="ds-sheet__sub">{subtitle}</div>}
            </div>
            <Dialog.Close className="ds-iconbtn" aria-label="Luk panel">
              <X size={18} aria-hidden />
            </Dialog.Close>
          </header>
          <div className="ds-sheet__body">{children}</div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
