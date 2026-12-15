import { createSelector } from '@reduxjs/toolkit'
import { projectsState } from './projectsSlice'

export const selectProjects = createSelector([projectsState], (state) => state.items)
export const selectProject = createSelector([projectsState], (state) => state.selected)
export const selectProjectsStatus = createSelector([projectsState], (state) => state.status)
export const selectProjectsError = createSelector([projectsState], (state) => state.error)
export const selectProjectsNeedRefresh = createSelector([projectsState], (state) => state.needsRefresh)
