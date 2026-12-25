import { megabytes } from '../../lib/text/format'
import type { ModelState, Preset } from '../../lib/api/types'
import styles from './ModelCard.module.css'

interface Props {
  best: ModelState
  fast: ModelState
  onDownload: (preset: Preset, switchJobs: boolean) => void
  /** The server refused to start a download. */
  problem?: string | null
  /** False while another primary action is on screen, so there is only ever one. */
  primary?: boolean
  /** Separation runs on the processor, which Best is slow on. */
  slow?: boolean
}

export function ModelCard({ best, fast, onDownload, problem = null, primary = true, slow = false }: Props) {
  const busy = best.downloading ? best : fast.downloading ? fast : null
  const error = problem ?? best.error ?? fast.error
  const failed = best.error ? 'best' : fast.error ? 'fast' : null
  const first: Preset = failed ?? (slow ? 'fast' : 'best')
  const second: Preset = first === 'best' ? 'fast' : 'best'
  const start = (preset: Preset) => onDownload(preset, preset === 'fast')
  const label = {
    best: `Download Best (${megabytes(best.size)})`,
    fast: `Start with Fast (${megabytes(fast.size)})`,
  }
  return (
    <section className={styles.card} aria-label="Model download">
      <div className={styles.text}>
        <h2 className="title">The separation model downloads once</h2>
        <span className={`small ${styles.detail}`}>
          {slow
            ? 'No graphics card is in use here, so Best will take hours on a long file. Start with Fast.'
            : `Best, ${megabytes(best.size)}, gives the cleaner result, and is also faster on a graphics card. Fast, ${megabytes(fast.size)}, always runs on the processor.`}
        </span>
        {error && <span className={`small ${styles.error}`}>{error}</span>}
      </div>
      {busy ? (
        <div className={styles.progress}>
          <div className={styles.track} aria-hidden="true">
            <div className={styles.fill} style={{ transform: `scaleX(${busy.size ? busy.done / busy.size : 0})` }} />
          </div>
          <span className="readout" role="status">
            {megabytes(busy.done)} of {megabytes(busy.size)}
            {busy.rate > 0 ? ` at ${(busy.rate / 1e6).toFixed(1)} MB/s` : ''}
          </span>
        </div>
      ) : (
        <div className={styles.actions}>
          <button type="button" className={primary ? 'btn-primary' : 'btn-quiet'} onClick={() => start(first)}>
            {error ? 'Retry' : label[first]}
          </button>
          <button type="button" className="btn-quiet" onClick={() => start(second)}>
            {label[second]}
          </button>
        </div>
      )}
    </section>
  )
}
