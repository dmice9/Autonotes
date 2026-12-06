package ru.mtuci.autonotesbackend.modules.notes.api.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;
import static org.springframework.test.web.servlet.setup.MockMvcBuilders.standaloneSetup;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import com.fasterxml.jackson.datatype.jsr310.JavaTimeModule;
import java.time.OffsetDateTime;
import java.util.Optional;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mapstruct.factory.Mappers;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.MediaType;
import org.springframework.http.converter.json.MappingJackson2HttpMessageConverter;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.method.annotation.AuthenticationPrincipalArgumentResolver;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.transaction.support.TransactionTemplate;
import ru.mtuci.autonotesbackend.exception.GlobalExceptionHandler;
import ru.mtuci.autonotesbackend.modules.filestorage.api.FileStorageFacade;
import ru.mtuci.autonotesbackend.modules.notes.impl.NoteFacadeImpl;
import ru.mtuci.autonotesbackend.modules.notes.impl.domain.LectureNote;
import ru.mtuci.autonotesbackend.modules.notes.impl.domain.NoteImage;
import ru.mtuci.autonotesbackend.modules.notes.impl.domain.NoteStatus;
import ru.mtuci.autonotesbackend.modules.notes.impl.mapper.NoteMapper;
import ru.mtuci.autonotesbackend.modules.notes.impl.repository.LectureNoteRepository;
import ru.mtuci.autonotesbackend.modules.notes.impl.repository.NoteImageRepository;
import ru.mtuci.autonotesbackend.modules.notes.impl.repository.OutboxEventRepository;
import ru.mtuci.autonotesbackend.modules.notes.impl.service.NoteService;
import ru.mtuci.autonotesbackend.modules.user.impl.domain.User;
import ru.mtuci.autonotesbackend.modules.user.impl.repository.UserRepository;
import ru.mtuci.autonotesbackend.security.SecurityUser;

@ExtendWith(MockitoExtension.class)
class NoteReadContractTest {

    private static final long NOTE_ID = 7L;
    private static final long OWNER_ID = 7L;
    private static final long OTHER_USER_ID = 8L;
    private static final String TITLE = "Lab 3 API contract";
    private static final String RECOGNIZED_TEXT = "Atomicity means all operations succeed or none do.";
    private static final String SUMMARY_TEXT = "A transaction commits all operations or rolls them back.";
    private static final String CREATED_AT = "2026-12-03T16:39:47Z";
    private static final String UPDATED_AT = "2026-12-03T16:39:54Z";

    @Mock
    private LectureNoteRepository noteRepository;

    private ObjectMapper objectMapper;
    private MockMvc mockMvc;

    @BeforeEach
    void setUp() {
        SecurityContextHolder.clearContext();
        objectMapper = new ObjectMapper()
                .registerModule(new JavaTimeModule())
                .disable(SerializationFeature.WRITE_DATES_AS_TIMESTAMPS);
        NoteMapper noteMapper = Mappers.getMapper(NoteMapper.class);
        NoteService noteService = new NoteService(
                noteRepository,
                mock(UserRepository.class),
                mock(OutboxEventRepository.class),
                mock(NoteImageRepository.class),
                objectMapper,
                mock(FileStorageFacade.class),
                mock(TransactionTemplate.class),
                noteMapper);
        NoteFacadeImpl facade = new NoteFacadeImpl(noteService, noteMapper);
        mockMvc = standaloneSetup(new NoteController(facade))
                .setControllerAdvice(new GlobalExceptionHandler())
                .setCustomArgumentResolvers(new AuthenticationPrincipalArgumentResolver())
                .setMessageConverters(new MappingJackson2HttpMessageConverter(objectMapper))
                .build();

        LectureNote note = createNote();
        when(noteRepository.findByIdAndUserId(anyLong(), anyLong())).thenAnswer(invocation -> {
            long noteId = invocation.getArgument(0);
            long userId = invocation.getArgument(1);
            return noteId == NOTE_ID && userId == OWNER_ID ? Optional.of(note) : Optional.empty();
        });
    }

    @AfterEach
    void clearAuthentication() {
        SecurityContextHolder.clearContext();
    }

    @Test
    @DisplayName("T-1 / FR-6 / US-6: владелец получает свой конспект")
    void ownerShouldReceiveNoteDetails() throws Exception {
        authenticate(OWNER_ID);

        mockMvc.perform(get("/api/v1/notes/{id}", NOTE_ID).accept(MediaType.APPLICATION_JSON))
                .andExpect(status().isCreated())
                .andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON))
                .andExpect(jsonPath("$.id").value(7))
                .andExpect(jsonPath("$.userId").value(7))
                .andExpect(jsonPath("$.title").value(TITLE))
                .andExpect(jsonPath("$.status").value("COMPLETED"))
                .andExpect(jsonPath("$.recognizedText").value(RECOGNIZED_TEXT))
                .andExpect(jsonPath("$.summaryText").value(SUMMARY_TEXT))
                .andExpect(jsonPath("$.createdAt").value(CREATED_AT))
                .andExpect(jsonPath("$.updatedAt").value(UPDATED_AT))
                .andExpect(jsonPath("$.images.length()").value(1))
                .andExpect(jsonPath("$.images[0].id").value(7))
                .andExpect(jsonPath("$.images[0].originalFileName").value("lecture.png"))
                .andExpect(jsonPath("$.images[0].orderIndex").value(0))
                .andExpect(jsonPath("$.images[0].fileSizeBytes").value(51725));

        verify(noteRepository).findByIdAndUserId(NOTE_ID, OWNER_ID);
    }

    @Test
    @DisplayName("T-2 / FR-6 / US-6 / NFR-2: чужой конспект недоступен")
    void anotherUserShouldReceive404WithoutNoteData() throws Exception {
        authenticate(OTHER_USER_ID);

        MvcResult result = mockMvc.perform(get("/api/v1/notes/{id}", NOTE_ID).accept(MediaType.APPLICATION_JSON))
                .andExpect(status().isNotFound())
                .andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON))
                .andExpect(jsonPath("$.status").value(404))
                .andExpect(jsonPath("$.message").value("Note not found with id: 7"))
                .andExpect(jsonPath("$.timestamp").isString())
                .andExpect(jsonPath("$.id").doesNotExist())
                .andExpect(jsonPath("$.userId").doesNotExist())
                .andExpect(jsonPath("$.title").doesNotExist())
                .andExpect(jsonPath("$.images").doesNotExist())
                .andExpect(jsonPath("$.recognizedText").doesNotExist())
                .andExpect(jsonPath("$.summaryText").doesNotExist())
                .andReturn();

        JsonNode error = objectMapper.readTree(result.getResponse().getContentAsByteArray());
        assertThat(error.size()).isEqualTo(3);
        assertThat(OffsetDateTime.parse(error.get("timestamp").asText())).isNotNull();
        verify(noteRepository).findByIdAndUserId(NOTE_ID, OTHER_USER_ID);
    }

    private LectureNote createNote() {
        LectureNote note = LectureNote.builder()
                .id(NOTE_ID)
                .user(createUser(OWNER_ID))
                .title(TITLE)
                .status(NoteStatus.COMPLETED)
                .recognizedText(RECOGNIZED_TEXT)
                .summaryText(SUMMARY_TEXT)
                .createdAt(OffsetDateTime.parse(CREATED_AT))
                .updatedAt(OffsetDateTime.parse(UPDATED_AT))
                .build();
        note.addImage(NoteImage.builder()
                .id(7L)
                .fileStoragePath("7/lecture.png")
                .originalFileName("lecture.png")
                .orderIndex(0)
                .fileSizeBytes(51725L)
                .build());
        return note;
    }

    private User createUser(long id) {
        return User.builder()
                .id(id)
                .username("contract_user_" + id)
                .email("contract_user_" + id + "@example.test")
                .password("unused-test-hash")
                .build();
    }

    private void authenticate(long userId) {
        SecurityUser principal = new SecurityUser(createUser(userId));
        var context = SecurityContextHolder.createEmptyContext();
        context.setAuthentication(new UsernamePasswordAuthenticationToken(principal, null, principal.getAuthorities()));
        SecurityContextHolder.setContext(context);
    }
}
