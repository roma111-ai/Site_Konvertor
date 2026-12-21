#pragma once
#include <condition_variable>
#include <filesystem>
#include <fstream>
#include <map>
#include <queue>
#include <random>
#include <thread>
#include <mutex>
#include <cstdio>

using namespace std;
namespace fs = std::filesystem;

struct Task {
    string id, input, target, output, filename, duration, direction;
    string status = "processing";
    int progress = 0;
    chrono::steady_clock::time_point finished;
};

string uuid() {
    thread_local random_device random;
    string id = "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx";
    for (char& c : id) {
        if (c == 'x') c = "0123456789abcdef"[random() % 16];
        if (c == 'y') c = "89ab"[random() % 4];
    }
    return id;
}

class Tasks {
    map<string, Task> jobs;
    queue<string> pending;
    mutex guard;
    condition_variable ready;
    bool stopping = false;
    thread worker, cleaner;
    vector<fs::path> previous_files;

    void clean_previous_files() {
        auto cutoff = fs::file_time_type::clock::now() - 30min;
        previous_files.erase(remove_if(previous_files.begin(), previous_files.end(),
            [&](const fs::path& path) {
                error_code ec;
                auto modified = fs::last_write_time(path, ec);
                if (ec) return ec == errc::no_such_file_or_directory;
                if (modified > cutoff) return false;
                fs::remove(path, ec);
                return !ec;
            }), previous_files.end());
    }

    void process() {
        unique_lock lock(guard);
        while (true) {
            ready.wait(lock, [&] { return stopping || !pending.empty(); });
            if (stopping) return;
            auto& job = jobs.at(pending.front());
            pending.pop();
            job.progress = 2;
            lock.unlock();

            // Все аргументы состоят из UUID и значений из закрытых списков.
            string command = "python backend/converters/convert.py " + job.input + " " +
                job.output + " " + job.duration + " " + job.direction;
            bool success = false;
#ifdef _WIN32
            FILE* pipe = _popen(command.c_str(), "r");
#else
            FILE* pipe = popen(command.c_str(), "r");
#endif
            if (pipe) {
                char line[64];
                while (fgets(line, sizeof(line), pipe)) {
                    lock_guard update(guard);
                    job.progress = clamp(atoi(line), 2, 99);
                }
#ifdef _WIN32
                success = _pclose(pipe) == 0;
#else
                success = pclose(pipe) == 0;
#endif
            }
            lock.lock();
            job.status = success ? "done" : "error";
            if (success) job.progress = 100;
            job.finished = chrono::steady_clock::now();
        }
    }

    void cleanup() {
        unique_lock lock(guard);
        while (!ready.wait_for(lock, 30s, [&] { return stopping; })) {
            clean_previous_files();
            for (auto it = jobs.begin(); it != jobs.end();) {
                auto& job = it->second;
                if (job.status != "processing" && chrono::steady_clock::now() - job.finished >= 30min) {
                    error_code a, b;
                    fs::remove(job.input, a);
                    fs::remove(job.output, b);
                    if (!a && !b) {
                        it = jobs.erase(it);
                        continue;
                    }
                }
                ++it;
            }
        }
    }

public:
    Tasks() {
        const regex generated("[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}[.](png|jpg|bmp|webp|ico|mp3|wav|ogg|pdf|txt|docx)");
        for (auto folder : {"uploads", "results"}) {
            fs::create_directories(folder);
            for (const auto& file : fs::directory_iterator(folder)) {
                if (file.is_regular_file() && regex_match(file.path().filename().u8string(), generated))
                    previous_files.push_back(file.path());
            }
        }
        clean_previous_files();
        worker = thread(&Tasks::process, this);
        cleaner = thread(&Tasks::cleanup, this);
    }

    ~Tasks() {
        {
            lock_guard lock(guard);
            stopping = true;
        }
        ready.notify_all();
        worker.join();
        cleaner.join();
    }

    void submit(const Task& job) {
        lock_guard lock(guard);
        jobs.emplace(job.id, job);
        pending.push(job.id);
        ready.notify_all();
    }

    Task get(const string& id) {
        lock_guard lock(guard);
        auto it = jobs.find(id);
        return it == jobs.end() ? Task{} : it->second;
    }
};
