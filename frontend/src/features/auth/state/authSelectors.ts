import { createSelector } from '@reduxjs/toolkit'
import { authState } from './authSlice'

export const selectAuth = createSelector([authState], (state) => state.user)
export const selectAuthStatus = createSelector([authState], (state) => state.status)
export const selectIsAuthenticated = createSelector([authState], (state) => state.isAuthenticated)
export const selectAuthChallenge = createSelector([authState], (state) => state.challenge)
export const selectAuthError = createSelector([authState], (state) => state.error)
export const selectAuthMessage = createSelector([authState], (state) => state.message)
