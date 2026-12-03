import { useCallback, useEffect, useMemo, useState } from 'react'
import type { FavoriteEntry } from '../api'

const STORAGE_KEY = 'jingchu-travel-pouch-v1'

function read(): FavoriteEntry[] {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed.filter((item) => item && item.kind && item.id && item.name) : []
  } catch {
    return []
  }
}

export function useFavorites() {
  const [items, setItems] = useState<FavoriteEntry[]>(() => (typeof window === 'undefined' ? [] : read()))

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items))
    } catch {
      // localStorage 不可用时保持内存态，不影响浏览与检索。
    }
  }, [items])

  const keys = useMemo(() => new Set(items.map((item) => `${item.kind}:${item.id}`)), [items])

  const has = useCallback((kind: FavoriteEntry['kind'], id: string) => keys.has(`${kind}:${id}`), [keys])

  const toggle = useCallback((entry: FavoriteEntry) => {
    setItems((current) => {
      const key = `${entry.kind}:${entry.id}`
      if (current.some((item) => `${item.kind}:${item.id}` === key)) {
        return current.filter((item) => `${item.kind}:${item.id}` !== key)
      }
      return [...current, entry]
    })
  }, [])

  const remove = useCallback((kind: FavoriteEntry['kind'], id: string) => {
    setItems((current) => current.filter((item) => !(item.kind === kind && item.id === id)))
  }, [])

  const clear = useCallback(() => setItems([]), [])

  return { items, has, toggle, remove, clear, count: items.length }
}
