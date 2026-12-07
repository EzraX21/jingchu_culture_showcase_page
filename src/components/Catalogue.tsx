import CultureMap from './CultureMap'
import GeneGraph from './GeneGraph'
import HeritageExplorer from './HeritageExplorer'
import InheritorExplorer from './InheritorExplorer'
import type { FavoriteEntry } from '../api'
import type { Language } from '../data'

interface Props {
  language: Language
  isFavorite: (kind: FavoriteEntry['kind'], id: string) => boolean
  onToggleFavorite: (entry: FavoriteEntry) => void
  onToast: (message: string) => void
  focusCity: string
  /** 由左侧导航驱动；组件本身不再渲染横向标签 */
  initialView?: 'heritage' | 'inheritors' | 'map' | 'graph'
  onOpenMap?: (city: string) => void
}

export default function Catalogue({
  language, isFavorite, onToggleFavorite, onToast, focusCity, initialView = 'heritage', onOpenMap,
}: Props) {
  if (initialView === 'inheritors') return <InheritorExplorer language={language} onToast={onToast} />
  if (initialView === 'map') {
    return (
      <CultureMap
        language={language}
        focusCity={focusCity}
        isFavorite={isFavorite}
        onToggleFavorite={onToggleFavorite}
        onToast={onToast}
      />
    )
  }
  if (initialView === 'graph') return <GeneGraph language={language} onToast={onToast} />
  return (
    <HeritageExplorer
      language={language}
      isFavorite={isFavorite}
      onToggleFavorite={onToggleFavorite}
      onToast={onToast}
      onOpenMap={onOpenMap ?? (() => {})}
    />
  )
}
