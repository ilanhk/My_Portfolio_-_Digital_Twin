import { passwordRules } from '../passwordRules'
import styles from './PasswordRules.module.css'

export default function PasswordRules({ password }: { password: string }) {
  return (
    <div className={styles.rules}>
      <p className={styles.heading}>Your password must have:</p>
      <ul>
        {passwordRules.map((rule) => {
          const met = rule.test(password)
          return (
            <li key={rule.label} className={met ? styles.met : password ? styles.unmet : undefined}>
              <span aria-hidden="true">{met ? '✓' : '•'}</span> {rule.label}
              <span className={styles.srOnly}>{met ? ' (met)' : ' (not met)'}</span>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
