import type { ReactNode } from 'react'
import {
  AudioLines, BarChart3, BookOpen, Boxes, GraduationCap, Layers, Map, Network,
  Route, Search, Sparkles, UserRound, Wand2,
} from 'lucide-react'
import type { Language } from '../data'

export type PaneId =
  | 'stage' | 'acoustics' | 'halls'
  | 'heritage' | 'inheritors' | 'map' | 'graph'
  | 'chat' | 'citation'
  | 'curator' | 'pouch'
  | 'library' | 'ops' | 'research'

interface NavItem {
  id: PaneId
  label: { zh: string; en: string }
  icon: ReactNode
  badge?: string
}

interface NavGroup {
  id: string
  label: { zh: string; en: string }
  items: NavItem[]
}

interface Props {
  pane: PaneId
  onSelect: (pane: PaneId) => void
  language: Language
  counts: { heritage: number; inheritors: number; sites: number; materials: number }
  brand: ReactNode
  footer?: ReactNode
}

export default function NavRail({ pane, onSelect, language, counts, brand, footer }: Props) {
  const zh = language === 'zh'

  const groups: NavGroup[] = [
    {
      id: 'explore',
      label: { zh: '云游', en: 'Explore' },
      items: [
        { id: 'stage', label: { zh: '数字展厅', en: '3D gallery' }, icon: <Boxes size={18} /> },
        { id: 'acoustics', label: { zh: '声学实验室', en: 'Acoustics lab' }, icon: <AudioLines size={18} />, badge: 'NEW' },
        { id: 'halls', label: { zh: 'UE 展厅', en: 'UE halls' }, icon: <Layers size={18} /> },
      ],
    },
    {
      id: 'catalogue',
      label: { zh: '图鉴', en: 'Catalogue' },
      items: [
        { id: 'heritage', label: { zh: '非遗名录', en: 'Records' }, icon: <BookOpen size={18} />, badge: String(counts.heritage) },
        { id: 'inheritors', label: { zh: '传承人', en: 'Inheritors' }, icon: <UserRound size={18} />, badge: String(counts.inheritors) },
        { id: 'map', label: { zh: '文化地图', en: 'Culture map' }, icon: <Map size={18} />, badge: String(counts.sites) },
        { id: 'graph', label: { zh: '基因图谱', en: 'Gene map' }, icon: <Network size={18} />, badge: 'NEW' },
      ],
    },
    {
      id: 'ask',
      label: { zh: '问答', en: 'Ask' },
      items: [
        { id: 'chat', label: { zh: '智能问答', en: 'Assistant' }, icon: <Sparkles size={18} />, badge: 'AI' },
        { id: 'citation', label: { zh: '引用工具', en: 'Citation tool' }, icon: <Search size={18} /> },
      ],
    },
    {
      id: 'curate',
      label: { zh: '策展', en: 'Curate' },
      items: [
        { id: 'curator', label: { zh: '路线规划', en: 'Plan a route' }, icon: <Route size={18} /> },
        { id: 'pouch', label: { zh: '我的行囊', en: 'My pouch' }, icon: <Wand2 size={18} /> },
      ],
    },
    {
      id: 'tools',
      label: { zh: '工具', en: 'Tools' },
      items: [
        { id: 'library', label: { zh: '知识库', en: 'Knowledge base' }, icon: <BookOpen size={18} />, badge: String(counts.materials) },
        { id: 'ops', label: { zh: '运营看板', en: 'Operations' }, icon: <BarChart3 size={18} /> },
        { id: 'research', label: { zh: '研究档案', en: 'Research' }, icon: <GraduationCap size={18} /> },
      ],
    },
  ]

  return (
    <aside className="nav-rail" aria-label={zh ? '主导航' : 'Main navigation'}>
      <div className="rail-brand">{brand}</div>

      <nav className="rail-nav">
        {groups.map((group) => (
          <div className="rail-group" key={group.id}>
            <p className="rail-group-label">{zh ? group.label.zh : group.label.en}</p>
            {group.items.map((item) => (
              <button
                key={item.id}
                className={`rail-item ${pane === item.id ? 'active' : ''}`}
                onClick={() => onSelect(item.id)}
                aria-current={pane === item.id ? 'page' : undefined}
              >
                <span className="rail-icon">{item.icon}</span>
                <span className="rail-text">{zh ? item.label.zh : item.label.en}</span>
                {item.badge && <em className="rail-badge">{item.badge}</em>}
              </button>
            ))}
          </div>
        ))}
      </nav>

      {footer && <div className="rail-footer">{footer}</div>}
    </aside>
  )
}
