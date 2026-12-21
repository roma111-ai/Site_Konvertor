#pragma once
#include <map>
#include <string>
#include <vector>

using namespace std;

const map<string, vector<string>> formats = {
    {"png", {"jpg", "webp", "bmp", "ico"}},
    {"jpg", {"png", "webp", "bmp"}},
    {"bmp", {"png", "jpg", "webp"}},
    {"webp", {"png", "jpg", "bmp"}},
    {"wav", {"mp3", "ogg"}},
    {"mp3", {"wav", "ogg"}},
    {"ogg", {"wav", "mp3"}},
    {"txt", {"pdf"}},
    {"docx", {"txt"}}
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
