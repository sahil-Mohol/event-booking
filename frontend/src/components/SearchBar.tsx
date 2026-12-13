import { useState, type FormEvent } from 'react'
import type { SearchFilters } from '../api/endpoints'
import { CATEGORIES } from '../api/types'
import { buttonClass, inputClass, labelClass, secondaryButtonClass } from './ui'

const EMPTY: Required<SearchFilters> = {
  name: '', venue: '', category: '', date_from: '', date_to: '', min_price: '', max_price: '',
}

export function SearchBar({ onSearch }: { onSearch: (filters: SearchFilters) => void }) {
  const [filters, setFilters] = useState(EMPTY)

  function field(key: keyof SearchFilters) {
    return {
      id: `search-${key}`,
      value: filters[key],
      className: inputClass,
      onChange: (e: { target: { value: string } }) => setFilters({ ...filters, [key]: e.target.value }),
    }
  }

  function submit(e: FormEvent) {
    e.preventDefault()
    onSearch(filters)
  }

  function clear() {
    setFilters(EMPTY)
    onSearch({})
  }

  return (
    <form onSubmit={submit} className="grid gap-3 rounded-lg border border-slate-200 bg-white p-4 sm:grid-cols-2 lg:grid-cols-4">
      <div><label htmlFor="search-name" className={labelClass}>Name</label><input {...field('name')} /></div>
      <div><label htmlFor="search-venue" className={labelClass}>Venue</label><input {...field('venue')} /></div>
      <div>
        <label htmlFor="search-category" className={labelClass}>Category</label>
        <select {...field('category')}>
          <option value="">Any</option>
          {CATEGORIES.map((c) => <option key={c} value={c} className="capitalize">{c}</option>)}
        </select>
      </div>
      <div className="grid grid-cols-2 gap-2">
        <div><label htmlFor="search-min_price" className={labelClass}>Min price</label><input type="number" min={0} step="0.01" {...field('min_price')} /></div>
        <div><label htmlFor="search-max_price" className={labelClass}>Max price</label><input type="number" min={0} step="0.01" {...field('max_price')} /></div>
      </div>
      <div><label htmlFor="search-date_from" className={labelClass}>From date</label><input type="date" {...field('date_from')} /></div>
      <div><label htmlFor="search-date_to" className={labelClass}>To date</label><input type="date" {...field('date_to')} /></div>
      <div className="flex items-end gap-2 sm:col-span-2">
        <button type="submit" className={buttonClass}>Search</button>
        <button type="button" onClick={clear} className={secondaryButtonClass}>Clear</button>
      </div>
    </form>
  )
}
