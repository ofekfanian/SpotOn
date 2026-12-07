import SwiftUI

/// Photograph a page, a sign or a menu; Apple Vision reads the English text on the
/// device and the user picks which words go into the Word Bank.
struct TextScanView: View {
    @EnvironmentObject var authVM: AuthViewModel
    @EnvironmentObject var wordBankVM: WordBankViewModel
    @Environment(\.colorScheme) private var scheme

    @State private var image: UIImage?
    @State private var words: [String] = []
    @State private var selected: Set<String> = []
    @State private var isScanning = false
    @State private var isSaving = false
    @State private var message: String?
    @State private var showCamera = false
    @State private var showLibrary = false

    private var cameraAvailable: Bool { UIImagePickerController.isSourceTypeAvailable(.camera) }
    /// Words the user can still add (not in the bank yet).
    private var newWords: [String] { words.filter { !wordBankVM.contains($0) } }

    var body: some View {
        ZStack(alignment: .bottom) {
            (scheme == .dark ? Color.darkBg : Color.lightBg).ignoresSafeArea()
            ScatteredLettersBackground().ignoresSafeArea()
            ScrollView(showsIndicators: false) {
                VStack(spacing: 22) {
                    header
                    imageArea
                    if isScanning {
                        VStack(spacing: 10) { ProgressView(); Text("Reading the text...").font(.caption).foregroundColor(.secondary) }
                            .padding(.vertical, 12)
                    } else if !words.isEmpty {
                        wordList
                    }
                    if let message, !isScanning {
                        Text(message).font(.subheadline).foregroundColor(.secondary)
                            .multilineTextAlignment(.center).padding(.horizontal)
                    }
                    VStack(spacing: 12) {
                        if cameraAvailable {
                            captureButton(title: "Photograph Text", icon: "camera.fill", gradient: LinearGradient.crystal) { showCamera = true }
                        }
                        captureButton(title: "Choose from Library", icon: "photo.on.rectangle", gradient: LinearGradient.crystalShort) { showLibrary = true }
                    }
                    .padding(.horizontal)
                    // Room for the floating tab bar, and for the Add button when words are picked.
                    Spacer(minLength: selected.isEmpty ? 100 : 170)
                }
                .padding(.top)
            }
            if !selected.isEmpty { addBar }
        }
        .navigationTitle("Scan Text").navigationBarTitleDisplayMode(.inline)
        .fullScreenCover(isPresented: $showCamera) { ImagePicker(sourceType: .camera) { handleNewImage($0) }.ignoresSafeArea() }
        .sheet(isPresented: $showLibrary) { ImagePicker(sourceType: .photoLibrary) { handleNewImage($0) }.ignoresSafeArea() }
        .applyTabBarVisibility()
    }

    // MARK: - Sections

    private var header: some View {
        VStack(spacing: 6) {
            Image(systemName: "text.viewfinder").font(.system(size: 40)).foregroundStyle(LinearGradient.crystal)
            Text("Photograph a page, a sign or a menu and pick the words you want to learn.")
                .font(.subheadline).foregroundColor(.secondary).multilineTextAlignment(.center)
        }
        .padding(.horizontal)
    }

    private var imageArea: some View {
        ZStack {
            if let image { Image(uiImage: image).resizable().scaledToFill() }
            else {
                RoundedRectangle(cornerRadius: 24).fill(.ultraThinMaterial)
                Image(systemName: "doc.text.viewfinder").font(.system(size: 44)).foregroundColor(.secondary)
            }
        }
        .frame(height: image == nil ? 180 : 220).frame(maxWidth: .infinity).clipShape(RoundedRectangle(cornerRadius: 24))
        .overlay(RoundedRectangle(cornerRadius: 24).strokeBorder(LinearGradient.crystal.opacity(0.4), lineWidth: 1.5))
        .padding(.horizontal)
    }

    private var wordList: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("\(words.count) words found").font(.headline)
                Spacer()
                if !newWords.isEmpty {
                    Button(selected.count == newWords.count ? "Clear" : "Select All") {
                        withAnimation(.snappy) {
                            selected = selected.count == newWords.count ? [] : Set(newWords)
                        }
                    }
                    .font(.subheadline.bold())
                }
            }
            LazyVGrid(columns: [GridItem(.adaptive(minimum: 104), spacing: 10)], spacing: 10) {
                ForEach(words, id: \.self) { wordChip($0) }
            }
        }
        .padding(18).background(.ultraThinMaterial).cornerRadius(22)
        .overlay(RoundedRectangle(cornerRadius: 22).strokeBorder(LinearGradient.crystal.opacity(0.35), lineWidth: 1))
        .padding(.horizontal)
    }

    private func wordChip(_ word: String) -> some View {
        let inBank = wordBankVM.contains(word)
        let isOn = selected.contains(word)
        let hebrew = VocabularyService.shared.translation(for: word)?.hebrew
        return Button {
            withAnimation(.snappy) {
                if isOn { selected.remove(word) } else { selected.insert(word) }
            }
        } label: {
            VStack(spacing: 3) {
                HStack(spacing: 4) {
                    if inBank || isOn {
                        Image(systemName: "checkmark.circle.fill").font(.caption2)
                    }
                    Text(word).font(.subheadline.bold()).lineLimit(1).minimumScaleFactor(0.7)
                }
                if let hebrew {
                    Text(hebrew).font(.caption2).lineLimit(1).opacity(0.8)
                }
            }
            .foregroundColor(isOn ? .white : (inBank ? .secondary : .primary))
            .frame(maxWidth: .infinity, minHeight: 50).padding(.horizontal, 6)
            .background(
                RoundedRectangle(cornerRadius: 14)
                    .fill(isOn ? AnyShapeStyle(LinearGradient.crystal) : AnyShapeStyle(Color.secondary.opacity(inBank ? 0.06 : 0.12)))
            )
        }
        .buttonStyle(.plain)
        .disabled(inBank || isSaving)
        .accessibilityLabel(inBank ? "\(word), already in your Word Bank" : word)
        .accessibilityAddTraits(isOn ? .isSelected : [])
    }

    private var addBar: some View {
        Button { Task { await addSelected() } } label: {
            HStack {
                if isSaving { ProgressView().tint(.white) }
                else { Label("Add \(selected.count) \(selected.count == 1 ? "Word" : "Words")", systemImage: "plus.circle.fill") }
            }
            .font(.headline).foregroundColor(.white)
            .frame(maxWidth: .infinity).frame(height: 54).background(LinearGradient.crystal).cornerRadius(16)
            .shadow(color: Color.crystalBlue.opacity(0.3), radius: 10, y: 4)
        }
        .disabled(isSaving)
        .padding(.horizontal).padding(.bottom, 12)
        .transition(.move(edge: .bottom).combined(with: .opacity))
    }

    private func captureButton(title: String, icon: String, gradient: LinearGradient, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Label(title, systemImage: icon).font(.headline).foregroundColor(.white)
                .frame(maxWidth: .infinity).frame(height: 52).background(gradient).cornerRadius(16)
                .shadow(color: Color.crystalBlue.opacity(0.25), radius: 8, y: 4)
        }
    }

    // MARK: - Actions

    private func handleNewImage(_ newImage: UIImage) {
        image = newImage; words = []; selected = []; message = nil; isScanning = true
        Task {
            let found = await AppleVisionService.shared.recognizeWords(in: newImage)
            await MainActor.run {
                isScanning = false
                withAnimation(.spring(response: 0.4, dampingFraction: 0.8)) { words = found }
                if found.isEmpty {
                    message = "No English words found. Try a sharper photo with the text filling the frame."
                }
            }
        }
    }

    private func addSelected() async {
        guard let uid = authVM.user?.uid else { return }
        isSaving = true
        let level = authVM.userProfile?.level ?? "intermediate"
        var addedCount = 0
        // Keep the order the words appear in the photo.
        for text in words where selected.contains(text) {
            let word = Word(word: text.prefix(1).uppercased() + text.dropFirst(),
                            translation: VocabularyService.shared.translation(for: text)?.hebrew ?? "",
                            definition: "",
                            context: "Scanned from a photo",
                            level: level)
            if await wordBankVM.addWord(word, uid: uid) { addedCount += 1 }   // AI enrichment fills the rest
        }
        if addedCount > 0 { try? await RealtimeDatabaseService.shared.addXP(10 * addedCount, for: uid) }
        isSaving = false
        withAnimation {
            selected = []
            message = addedCount > 0
                ? "Added \(addedCount) \(addedCount == 1 ? "word" : "words") to your Word Bank (+\(10 * addedCount) XP)."
                : "Couldn't save the words. Check your connection and try again."
        }
    }
}

#Preview("Light") {
    NavigationStack { TextScanView() }.environmentObject(AuthViewModel()).environmentObject(WordBankViewModel())
        .preferredColorScheme(.light)
}
#Preview("Dark") {
    NavigationStack { TextScanView() }.environmentObject(AuthViewModel()).environmentObject(WordBankViewModel())
        .preferredColorScheme(.dark)
}
