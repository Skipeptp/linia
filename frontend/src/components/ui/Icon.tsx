const shapes = {
  calendar: 'M6 3v4m12-4v4M3 9h18M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2Z',
  users: 'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2m18 0v-2a4 4 0 0 0-3-4m-2-11a4 4 0 0 1 0 8M13 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
  user: 'M4 21v-2a4 4 0 0 1 4-4h8a4 4 0 0 1 4 4v2M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
  moon: 'M20.9 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10Z',
  sun: 'M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0Z',
  clock: 'M12 7v5l3 2M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z',
  book: 'M4 4h6a2 2 0 0 1 2 2v15a2 2 0 0 0-2-2H4V4Zm16 0h-6a2 2 0 0 0-2 2v15a2 2 0 0 1 2-2h6V4Z',
  file: 'M6 3h8l4 4v14H6V3Zm8 0v5h4M9 12h6m-6 4h6',
  card: 'M3 6h18v13H3V6Zm0 4h18m-15 5h4',
  chat: 'M4 5h16v12H9l-5 4V5Zm4 5h8m-8 3h5',
  bell: 'M5 17h14l-2-3V9a5 5 0 0 0-10 0v5l-2 3Zm5 3a2 2 0 0 0 4 0',
  chart: 'M4 3v17h17M8 16v-4m5 4V8m5 8v-6',
  plus: 'M12 5v14M5 12h14',
  left: 'm15 6-6 6 6 6',
  right: 'm9 6 6 6-6 6',
  exit: 'M10 4H4v16h6m4-12 4 4-4 4m-5-4h9',
  close: 'm6 6 12 12M18 6 6 18',
} as const

export type IconName = keyof typeof shapes
export function Icon({ name }: { name: IconName }) {
  return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d={shapes[name]} />
  </svg>
}
