import styles from './ChartDataTable.module.css'

type Props = {
  label: string
  firstColumn: string
  rows: { label: string; count: number }[]
}

export default function ChartDataTable({ label, firstColumn, rows }: Props) {
  return (
    <details className={styles.details}>
      <summary>View data as a table</summary>
      <table>
        <caption>{label}</caption>
        <thead>
          <tr><th scope="col">{firstColumn}</th><th scope="col">Count</th></tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.label}><th scope="row">{row.label}</th><td>{row.count}</td></tr>
          ))}
        </tbody>
      </table>
    </details>
  )
}
