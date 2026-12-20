import { configureStore } from '@reduxjs/toolkit'
import authReducer from '../features/auth/state/authSlice'
import chatReducer from '../features/chat/state/chatSlice'
import projectsReducer from '../features/projects/state/projectsSlice'
import usersReducer from '../features/users/state/usersSlice'
import visitorsReducer from '../features/visitors/state/visitorsSlice'
import unknownQuestionsReducer from '../features/unknownQuestions/state/unknownQuestionsSlice'
import conversationsReducer from '../features/conversations/state/conversationsSlice'

export const store = configureStore({
  reducer: { authReducer, chatReducer, projectsReducer, usersReducer, visitorsReducer, unknownQuestionsReducer, conversationsReducer },
})

export type RootState = ReturnType<typeof store.getState>
export type AppDispatch = typeof store.dispatch