export interface RondaSlotTheme {
  period: string;
  pillClass: string;
  dotClass: string;
  leftBarClass: string;
  iconBgClass: string;
}

const SLOT_THEMES: RondaSlotTheme[] = [
  {
    period: 'Morning 1',
    pillClass: 'bg-amber-50 text-amber-800 border-amber-300',
    dotClass: 'bg-amber-500',
    leftBarClass: 'border-l-amber-500',
    iconBgClass: 'bg-amber-50 text-amber-700',
  },
  {
    period: 'Morning 2',
    pillClass: 'bg-sky-50 text-sky-800 border-sky-300',
    dotClass: 'bg-sky-500',
    leftBarClass: 'border-l-sky-500',
    iconBgClass: 'bg-sky-50 text-sky-700',
  },
  {
    period: 'Midday',
    pillClass: 'bg-orange-50 text-orange-800 border-orange-300',
    dotClass: 'bg-orange-500',
    leftBarClass: 'border-l-orange-500',
    iconBgClass: 'bg-orange-50 text-orange-700',
  },
  {
    period: 'Afternoon',
    pillClass: 'bg-teal-50 text-teal-800 border-teal-300',
    dotClass: 'bg-teal-500',
    leftBarClass: 'border-l-teal-500',
    iconBgClass: 'bg-teal-50 text-teal-700',
  },
  {
    period: 'Evening',
    pillClass: 'bg-indigo-50 text-indigo-800 border-indigo-300',
    dotClass: 'bg-indigo-500',
    leftBarClass: 'border-l-indigo-500',
    iconBgClass: 'bg-indigo-50 text-indigo-700',
  },
];

export function getRondaSlotTheme(stepId: string, fallbackIndex = 0): RondaSlotTheme {
  const m = /WF-?0?(\d+)/i.exec(stepId || '');
  const idx = m ? Math.max(0, Number(m[1]) - 1) : Math.max(0, fallbackIndex);
  return SLOT_THEMES[idx % SLOT_THEMES.length];
}
