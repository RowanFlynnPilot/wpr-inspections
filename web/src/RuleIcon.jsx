import { familyOf } from './ruleFamily.js'

// One small line drawing per subject. All share a stroke and a colour:
// the picture says what a rule is about, never how serious the item was.
const PATHS = {
  hands: <><path d="M12 3.5c2.6 3 4.5 5.4 4.5 7.6a4.5 4.5 0 0 1-9 0c0-2.2 1.900-4.600 4.500-7.600Z" /><path d="M5 17.500c2 1.300 3.500 1.300 5 0s3-1.300 4.500 0 3 1.300 4.500 0M5 20.500c2 1.300 3.500 1.300 5 0s3-1.300 4.500 0 3 1.300 4.500 0" /></>,
  temperature: <><path d="M10 14.200V5.500a2 2 0 0 1 4 0v8.700a4 4 0 1 1-4 0Z" /><path d="M12 9v8.500M16.500 6h2M16.500 9h2M16.500 12h2" /></>,
  date: <><rect x="4" y="5.500" width="16" height="14.500" rx="2" /><path d="M4 10h16M8.500 3.500v4M15.500 3.500v4M8.500 14h3v3h-3z" /></>,
  separate: <><rect x="3.500" y="6" width="7" height="12" rx="1.500" /><rect x="13.500" y="6" width="7" height="12" rx="1.500" /><path d="M12 3.500v2.500M12 8.500v2.500M12 13.500v2.500M12 18.500v2" /></>,
  person: <><circle cx="12" cy="8" r="3.500" /><path d="M5 20c.600-3.800 3.300-6 7-6s6.400 2.200 7 6" /></>,
  label: <><path d="M3.500 12.200V4.500h7.700l9.300 9.300-7.700 7.700-9.300-9.300Z" /><circle cx="8" cy="9" r="1.300" /></>,
  clean: <><path d="M12 3.500l1.700 5.300 5.300 1.700-5.300 1.700L12 17.500l-1.700-5.300L5 10.500l5.300-1.700L12 3.500Z" /><path d="M18.500 15.500v5M16 18h5" /></>,
  equipment: <><path d="M14.500 5.500a4.200 4.200 0 0 0-5.200 5.200L3.800 16.200a2 2 0 0 0 2.800 2.800l5.500-5.500a4.200 4.200 0 0 0 5.200-5.200l-2.700 2.700-2.400-.700-.700-2.400 2.700-2.700Z" transform="translate(1 0)" /></>,
  plumbing: <><path d="M4 8h9a3 3 0 0 1 3 3v2M4 5.500v5M13.500 13h5" /><path d="M16 16c1.200 1.500 2 2.500 2 3.500a2 2 0 0 1-4 0c0-1 .800-2 2-3.500Z" /></>,
  building: <><path d="M3.500 5.500h17v13h-17zM3.500 10h17M3.500 14.200h17M9 5.500V10M15 5.500V10M12 10v4.200M6.500 14.200v4.300M17.500 14.200v4.300M12 14.200v4.300" /></>,
  pest: <><ellipse cx="12" cy="13" rx="4" ry="5.500" /><path d="M12 7.500V4M9.500 5l2.500 2.500L14.500 5M8 11H4.500M8 14.500H4.500M16 11h3.500M16 14.500h3.500M8.700 17l-2.500 2.500M15.300 17l2.500 2.500" /></>,
  chemical: <><path d="M9.500 3.500h5M10.500 3.500v5.200L5.200 18a1.700 1.700 0 0 0 1.500 2.500h10.600a1.700 1.700 0 0 0 1.500-2.500l-5.300-9.300V3.500" /><path d="M7.800 14.500h8.400" /></>,
  food: <><path d="M12 8c-2-1.800-5.500-1.300-6.300 2-.800 3.400 1 8.500 3.800 9.800 1 .500 1.700-.200 2.500-.200s1.500.700 2.500.200c2.800-1.300 4.600-6.400 3.800-9.800-.800-3.300-4.300-3.800-6.300-2Z" /><path d="M12 8c0-2 .800-3.500 2.500-4.500" /></>,
  rule: <><rect x="5.500" y="4" width="13" height="16.500" rx="1.500" /><path d="M9 9h6M9 12.500h6M9 16h3.500" /></>,
}

/** Decorative: the rule's name is always printed beside it. */
export default function RuleIcon({ code }) {
  return (
    <svg className="rule-icon" viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"
      fill="none" stroke="currentColor" stroke-width="1.500" stroke-linecap="round" stroke-linejoin="round">
      {PATHS[familyOf(code)]}
    </svg>
  )
}
