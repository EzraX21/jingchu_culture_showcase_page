import { useEffect, useState } from 'react'
import { BookOpen, Map, Network, UserRound } from 'lucide-react'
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
  initialView?: View
}

type View = 'heritage' | 'inheritors' | 'map' | 'graph'

export default function Catalogue({ language, isFavorite, onToggleFavorite, onToast, focusCity, initialView = 'heritage' }: Props) {
  const [view, setView] = useState<View>(initialView)

  useEffect(() => { setView(initialView) }, [initialView])
  const zh = language !== 'en'

  const views: { id: View; label: string; icon: typeof BookOpen; count?: string }[] = [
    { id: 'heritage', label: zh ? '非遗名录' : 'Catalogue', icon: BookOpen, count: '145' },
    { id: 'inheritors', label: zh ? '传承人' : 'Inheritors', icon: UserRound, count: '141' },
    { id: 'map', label: zh ? '文化地图' : 'Map', icon: Map, count: '12' },
    { id: 'graph', label: zh ? '基因图谱' : 'Gene map', icon: Network, count: 'NEW' },
  ]

  return (
    <section className="catalogue">
      <div className="catalogue-subtabs" role="tablist" aria-label={zh ? '图鉴分区' : 'Catalogue sections'}>
        {views.map((item) => {
          const Icon = item.icon
          return (
            <button
              key={item.id}
              role="tab"
              aria-selected={view === item.id}
              className={view === item.id ? 'active' : ''}
              onClick={() => setView(item.id)}
            >
              <Icon size={15} />
              <span>{item.label}</span>
              {item.count && <b>{item.count}</b>}
            </button>
          )
        })}
      </div>

      {view === 'heritage' && (
        <HeritageExplorer
          language={language}
          isFavorite={isFavorite}
          onToggleFavorite={onToggleFavorite}
          onToast={onToast}
          onOpenMap={(city) => { void city; setView('map') }}
        />
      )}
      {view === 'inheritors' && <InheritorExplorer language={language} onToast={onToast} />}
      {view === 'map' && (
        <CultureMap
          language={language}
          focusCity={focusCity}
          isFavorite={isFavorite}
          onToggleFavorite={onToggleFavorite}
          onToast={onToast}
        />
      )}
      {view === 'graph' && <GeneGraph language={language} onToast={onToast} />}
    </section>
  )
}
