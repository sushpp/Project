import { configureStore, createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { api } from '../api/client';

export const fetchHcps = createAsyncThunk('crm/fetchHcps', () => api.getHcps());
export const fetchInteractions = createAsyncThunk('crm/fetchInteractions', (hcpId) =>
  api.getInteractions(hcpId)
);
export const submitInteraction = createAsyncThunk('crm/submitInteraction', (data) =>
  api.createInteraction(data)
);
export const sendChatMessage = createAsyncThunk(
  'crm/sendChatMessage',
  ({ message, sessionId, repName }) => api.chat(message, sessionId, repName)
);

const crmSlice = createSlice({
  name: 'crm',
  initialState: {
    hcps: [],
    interactions: [],
    loading: false,
    error: null,
    mode: 'form',
    repName: 'Field Rep',
    chatMessages: [],
    chatSessionId: null,
    lastToolCalls: [],
    submitSuccess: false,
  },
  reducers: {
    setMode: (state, action) => {
      state.mode = action.payload;
    },
    setRepName: (state, action) => {
      state.repName = action.payload;
    },
    clearChat: (state) => {
      state.chatMessages = [];
      state.chatSessionId = null;
      state.lastToolCalls = [];
    },
    clearSubmitSuccess: (state) => {
      state.submitSuccess = false;
    },
    addChatMessage: (state, action) => {
      state.chatMessages.push(action.payload);
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHcps.pending, (state) => {
        state.loading = true;
      })
      .addCase(fetchHcps.fulfilled, (state, action) => {
        state.loading = false;
        state.hcps = action.payload;
      })
      .addCase(fetchHcps.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message;
      })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.interactions = action.payload;
      })
      .addCase(submitInteraction.fulfilled, (state, action) => {
        state.submitSuccess = true;
        state.interactions.unshift(action.payload);
      })
      .addCase(sendChatMessage.pending, (state, action) => {
        state.chatMessages.push({
          role: 'user',
          content: action.meta.arg.message,
        });
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.chatSessionId = action.payload.session_id;
        state.chatMessages.push({
          role: 'assistant',
          content: action.payload.reply,
        });
        state.lastToolCalls = action.payload.tool_calls || [];
        if (action.payload.interaction) {
          state.interactions.unshift(action.payload.interaction);
        }
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.chatMessages.push({
          role: 'assistant',
          content: `Error: ${action.error.message}`,
        });
      });
  },
});

export const { setMode, setRepName, clearChat, clearSubmitSuccess, addChatMessage } =
  crmSlice.actions;

export const store = configureStore({
  reducer: { crm: crmSlice.reducer },
});
