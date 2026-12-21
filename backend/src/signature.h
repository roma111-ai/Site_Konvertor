#pragma once
#include <string>
#include <string_view>

// Сигнатура служит первым фильтром. Полную структуру проверяет декодер.
bool valid_signature(const std::string& ext, std::string_view data) {
    auto starts = [&](std::string_view magic) { return data.substr(0, magic.size()) == magic; };
    if (ext == "png") return starts("\x89PNG\r\n\x1a\n");
    if (ext == "jpg") return starts("\xff\xd8\xff");
    if (ext == "bmp") return starts("BM");
    if (ext == "ogg") return starts("OggS");
    if (ext == "mp3") return starts("ID3") || (data.size() >= 2 &&
        static_cast<unsigned char>(data[0]) == 255 && (data[1] & 0xe0) == 0xe0);
    if (ext == "webp" || ext == "wav")
        return starts("RIFF") && data.size() >= 12 &&
            data.substr(8, 4) == (ext == "wav" ? "WAVE" : "WEBP");
    if (ext == "docx") return starts("PK\x03\x04") &&
        data.find("word/document.xml") != std::string_view::npos;
    return ext == "txt" && data.find('\0') == std::string_view::npos;
}
