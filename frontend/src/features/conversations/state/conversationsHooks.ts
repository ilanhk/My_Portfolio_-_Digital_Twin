import { useCallback } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import type { AppDispatch } from '../../../app/store'
import { 
  selectConversations,
  selectConversationsStatus,
  selectConversationsError,
  selectConversationsHasMore,
  selectConversationStats,
  selectConversationStatsStatus,
  selectMessagesPerConversation,
  selectMessagesPerConversationStatus,
  selectMessagesPerConversationError,
} from './conversationsSelectors'
import { loadConversations, loadConversationStats, loadMessagesPerConversation, generateConversationTitle } from './conversationsSlice'
import type { Range } from '../../../components/TimeSeriesBarChart/TimeSeriesBarChart'



export const useSelectConversations = () => useSelector(selectConversations)
export const useSelectConversationsStatus = () => useSelector(selectConversationsStatus)
export const useSelectConversationsError = () => useSelector(selectConversationsError)
export const useSelectConversationsHasMore = () => useSelector(selectConversationsHasMore)

export const useSelectConversationStats = () => useSelector(selectConversationStats)
export const useSelectConversationStatsStatus = () => useSelector(selectConversationStatsStatus)
export const useSelectMessagesPerConversation = () => useSelector(selectMessagesPerConversation)
export const useSelectMessagesPerConversationStatus = () => useSelector(selectMessagesPerConversationStatus)
export const useSelectMessagesPerConversationError = () => useSelector(selectMessagesPerConversationError)

export const useLoadMessagesPerConversation = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback(() => dispatch(loadMessagesPerConversation()), [dispatch])
}

export const useLoadConversations = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((offset = 0) => dispatch(loadConversations(offset)), [dispatch])
}

export const useLoadConversationStats = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((range: Range) => dispatch(loadConversationStats(range)), [dispatch])
}

export const useGenerateConversationTitle = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((id: number) => dispatch(generateConversationTitle(id)), [dispatch])
}