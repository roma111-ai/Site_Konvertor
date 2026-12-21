#pragma once
#include <map>
#include <string>
#include <vector>

using namespace std;

const map<string, vector<string>> formats = {
    {"png", {"jpg", "webp", "bmp", "ico", "wav"}},
    {"jpg", {"png", "webp", "bmp", "wav"}},
    {"bmp", {"png", "jpg", "webp", "wav"}},
    {"webp", {"png", "jpg", "bmp", "wav"}},
    {"wav", {"mp3", "ogg", "png"}},
    {"mp3", {"wav", "ogg", "png"}},
    {"ogg", {"wav", "mp3", "png"}},
    {"txt", {"pdf"}}, {"docx", {"txt"}}
};

string formats_json() {
    string json = "{";
    for (const auto& [source, targets] : formats) {
        if (json.size() > 1) json += ",";
        json += "\"" + source + "\":[";
        for (const auto& target : targets) {
            if (json.back() != '[') json += ",";
            json += "\"" + target + "\"";
        }
        json += "]";
    }
    return json + "}";
}
