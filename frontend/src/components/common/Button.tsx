import type { ButtonHTMLAttributes } from 'react';
import { Link, type LinkProps } from 'react-router-dom';

type ButtonVariant = 'primary' | 'secondary' | 'quiet';
type ButtonSize = 'md' | 'sm';

interface StyleProps {
  variant?: ButtonVariant;
  size?: ButtonSize;
}

const variantClass: Record<ButtonVariant, string> = {
  primary: 'action',
  secondary: 'action-secondary',
  quiet: 'action-quiet',
};

function classes({ variant = 'primary', size = 'md' }: StyleProps, extra?: string) {
  return [variantClass[variant], size === 'sm' && 'action-sm', extra]
    .filter(Boolean)
    .join(' ');
}

export type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & StyleProps;

/** A native button. Defaults to type="button" so it never submits a form by accident. */
export function Button({
  variant,
  size,
  className,
  type = 'button',
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      className={classes({ variant, size }, className)}
      {...props}
    />
  );
}

export type ButtonLinkProps = LinkProps & StyleProps;

/** A router link styled as a button, for navigation actions. */
export function ButtonLink({ variant, size, className, ...props }: ButtonLinkProps) {
  return <Link className={classes({ variant, size }, className)} {...props} />;
}
