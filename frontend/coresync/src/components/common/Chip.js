import Icon from './Icon';

const STATUS_ICON = { success: 'check', danger: 'alert', warning: 'warning', info: 'info', neutral: null };

/**
 * Chip (DS-12), always a pill:
 *   neutral                       plain label
 *   value  (color = value accent) coloured dot + name
 *   status (tone)                 icon + text on the tone's tint (success / danger / warning / info / neutral)
 *   count                         a number
 */
export default function Chip({ variant = 'neutral', tone = 'neutral', color, icon, className = '', style, children, ...rest }) {
  const iconName = icon ?? (variant === 'status' ? STATUS_ICON[tone] : null);
  return (
    <span className={`cs-chip cs-chip-${variant} ${variant === 'status' ? `cs-tone-${tone}` : ''} ${className}`.trim()}
      style={color ? { ...style, '--value-color': color } : style} {...rest}>
      {variant === 'value' && <span className="cs-chip-dot" aria-hidden="true" />}
      {iconName && <Icon name={iconName} />}
      {children}
    </span>
  );
}
