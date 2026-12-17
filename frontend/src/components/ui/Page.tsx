import type { ReactNode } from 'react'
import { ApiError, errorText } from '../../lib/api'

export function Page({ title, description, actions, children }: {
  title: string; description?: string; actions?: ReactNode; children: ReactNode
}) {
  return <>
    <header className="page-header">
      <div><h1>{title}</h1>{description && <p>{description}</p>}</div>
      {actions}
    </header>
    {children}
  </>
}

export function ErrorMessage({ error }: { error: unknown }) {
  return error ? <p className="error" role="alert">{errorText(error)}</p> : null
}

export function FieldError({ error, name }: { error: unknown; name: string }) {
  const message = error instanceof ApiError ? error.fields[name] : undefined
  return message ? <small className="field-error" role="alert">{message}</small> : null
}
