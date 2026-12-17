export function Avatar({ name, src }: { name: string; src?: string | null }) {
  const initials = name.trim().split(/\s+/).slice(0, 2).map(word => word.charAt(0)).join('')
  return <span className="avatar" aria-hidden="true">
    {src ? <img src={src} alt="" /> : initials}
  </span>
}
