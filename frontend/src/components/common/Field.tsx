import type { ReactNode } from 'react';

/** Accessibility props to spread onto the input, select or textarea inside a Field. */
export interface FieldControlProps {
  id: string;
  'aria-describedby'?: string;
  'aria-invalid'?: true;
}

interface FieldProps {
  id: string;
  label: string;
  hint?: string;
  error?: string;
  /** Receives the id and ARIA wiring for the control, so label, hint and error stay connected. */
  children: (control: FieldControlProps) => ReactNode;
  className?: string;
}

/**
 * Label + control + hint + error, wired together for screen readers.
 *
 * <Field id="budget" label="Weekly budget" hint="In Turkish lira" error={errors.budget}>
 *   {(control) => <input className="input" type="number" {...control} />}
 * </Field>
 */
export default function Field({ id, label, hint, error, children, className }: FieldProps) {
  const hintId = hint ? `${id}-hint` : undefined;
  const errorId = error ? `${id}-error` : undefined;
  const describedBy = [hintId, errorId].filter(Boolean).join(' ') || undefined;

  return (
    <div className={['flex flex-col gap-2', className].filter(Boolean).join(' ')}>
      <label htmlFor={id} className="field-label">
        {label}
      </label>
      {hint && (
        <p id={hintId} className="field-hint">
          {hint}
        </p>
      )}
      {children({
        id,
        'aria-describedby': describedBy,
        'aria-invalid': error ? true : undefined,
      })}
      {error && (
        <p id={errorId} className="field-error">
          {error}
        </p>
      )}
    </div>
  );
}
