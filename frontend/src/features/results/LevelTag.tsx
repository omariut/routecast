import type { Level } from '../../api/types'
import { levelKey, levelLabel } from '../../lib/levels'
import styles from './Results.module.css'

export function LevelTag({ level }: { level: Level }) {
  const key = levelKey(level).toLowerCase()
  return (
    <span
      className={styles.levelTag}
      style={{ background: `var(--level-${key})`, color: `var(--level-${key}-ink)` }}
      data-unknown={level === null}
    >
      {levelLabel(level)}
    </span>
  )
}
