// Every inline SVG icon used by the Dashboard.

function Svg({ className, strokeWidth = 2, children }) {
  return (
    <svg
      className={className}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {children}
    </svg>
  )
}

export function SendIcon() {
  return (
    <Svg strokeWidth="2.2">
      <path d="M12 19V5M5 12l7-7 7 7" />
    </Svg>
  )
}

export function PlusIcon() {
  return (
    <Svg>
      <path d="M12 5v14M5 12h14" />
    </Svg>
  )
}

export function TrashIcon() {
  return (
    <Svg strokeWidth="1.8">
      <path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3" />
    </Svg>
  )
}

export function PanelRightIcon() {
  return (
    <Svg strokeWidth="1.8">
      <rect x="3" y="4" width="18" height="16" rx="2.5" />
      <path d="M15 4v16" />
    </Svg>
  )
}

export function WrenchIcon() {
  return (
    <Svg className="tool-icon">
      <path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4Z" />
    </Svg>
  )
}

export function CheckIcon() {
  return (
    <Svg className="tool-icon">
      <path d="M5 12.5 10 17l9-10" />
    </Svg>
  )
}

export function CrossIcon() {
  return (
    <Svg className="tool-icon">
      <path d="M6 6l12 12M18 6 6 18" />
    </Svg>
  )
}
