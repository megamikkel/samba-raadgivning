import type { Page } from '@playwright/test';

export const CASES = ['TK-01', 'TK-02', 'TK-03', 'TK-04', 'TK-05', 'TK-06', 'TK-07'];
export const DIRS = ['a', 'b', 'c'] as const;

export async function open(page: Page, hash: string) {
  await page.goto(`/#${hash}`);
  await page.locator('.shell, .ov, .gal, .ds-error').first().waitFor();
}

/** Er elementet synligt uden at rulle (i vinduet og i alle rullende forældre)? */
export async function visibleWithoutScroll(page: Page, selector: string): Promise<{ visible: boolean; scrollPx: number }> {
  return page.evaluate((sel) => {
    const el = document.querySelector(sel) as HTMLElement | null;
    if (!el) return { visible: false, scrollPx: -1 };
    const r = el.getBoundingClientRect();
    let top = 0;
    let bottom = window.innerHeight;
    let p = el.parentElement;
    while (p) {
      const s = getComputedStyle(p);
      if (/(auto|scroll|hidden)/.test(s.overflowY)) {
        const pr = p.getBoundingClientRect();
        top = Math.max(top, pr.top);
        bottom = Math.min(bottom, pr.bottom);
      }
      p = p.parentElement;
    }
    const visible = r.top >= top - 1 && r.top + Math.min(r.height, 40) <= bottom + 1;
    return { visible, scrollPx: visible ? 0 : Math.round(r.top + Math.min(r.height, 40) - bottom) };
  }, selector);
}
