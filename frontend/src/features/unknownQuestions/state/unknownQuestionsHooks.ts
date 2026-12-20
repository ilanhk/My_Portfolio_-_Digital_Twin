import { useCallback } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import type { AppDispatch } from '../../../app/store'
import { deleteUnknownQuestion, getUnknownQuestions } from './unknownQuestionsSlice'
import type { UnknownQuestionsPage } from './unknownQuestionsSlice'
import {
  selectUnknownQuestions,
  selectUnknownQuestionsError,
  selectUnknownQuestionsNeedRefresh,
  selectUnknownQuestionsStatus,
} from './unknownQuestionsSelectors'

export const useSelectUnknownQuestions = () => useSelector(selectUnknownQuestions)
export const useSelectUnknownQuestionsStatus = () => useSelector(selectUnknownQuestionsStatus)
export const useSelectUnknownQuestionsError = () => useSelector(selectUnknownQuestionsError)
export const useSelectUnknownQuestionsNeedRefresh = () => useSelector(selectUnknownQuestionsNeedRefresh)

export const useGetUnknownQuestions = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback(
    (page: UnknownQuestionsPage = {}) => dispatch(getUnknownQuestions(page)),
    [dispatch],
  )
}

export const useDeleteUnknownQuestion = () => {
  const dispatch = useDispatch<AppDispatch>()
  return useCallback((id: number) => dispatch(deleteUnknownQuestion(id)), [dispatch])
}
