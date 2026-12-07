import {
  Calculator,
  CalendarClock,
  CircleDot,
  FileCheck2,
  FileQuestionMark,
  GitCompareArrows,
  OctagonAlert,
  Package,
  Scale,
  TrendingDown,
  TrendingUp,
  Workflow,
  Wallet,
  House,
  PiggyBank,
  ChartLine,
  Umbrella,
  Landmark,
  Receipt,
  UserRound,
  type LucideIcon,
} from 'lucide-react';
import type { AttentionKind, Domain, Provenance } from '../data/types';

/** Ét ikon pr. opmærksomhedsklasse. Ikonet bærer betydning sammen med tekst og farve. */
export const KIND_ICON: Record<AttentionKind, LucideIcon> = {
  critical: OctagonAlert,
  deadline: CalendarClock,
  legal: Scale,
  conflict: GitCompareArrows,
  missing: FileQuestionMark,
  risk: TrendingDown,
  opportunity: TrendingUp,
  info: CircleDot,
  product: Package,
};

export const PROVENANCE_ICON: Record<Provenance, LucideIcon> = {
  agent: Workflow,
  motor: Calculator,
  forhaandsskrevet: FileCheck2,
};

export const DOMAIN_ICON: Record<Domain, LucideIcon> = {
  kunde: UserRound,
  budget: Wallet,
  bolig: House,
  opsparing: PiggyBank,
  investering: ChartLine,
  pension: Umbrella,
  gaeld: Landmark,
  skat: Receipt,
};
