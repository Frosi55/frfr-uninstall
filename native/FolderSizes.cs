// Measures folders in parallel. Reads one path per line (UTF-8) and prints "index<TAB>bytes" as each one finishes.
// Built with the C# compiler that ships with Windows, so it needs nothing installed.
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

static class FolderSizes
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode, Pack = 4)]
    struct FindData
    {
        public uint Attributes;
        public long Created, Accessed, Written;
        public uint SizeHigh, SizeLow, Reserved0, Reserved1;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string Name;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 14)] public string ShortName;
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr FindFirstFileExW(string path, int level, out FindData data, int search, IntPtr filter, int flags);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    static extern bool FindNextFileW(IntPtr handle, out FindData data);
    [DllImport("kernel32.dll")]
    static extern bool FindClose(IntPtr handle);

    const uint Directory = 0x10, Link = 0x400;

    static long Files(string folder, List<string> inner)
    {
        FindData data;
        long total = 0;
        IntPtr handle = FindFirstFileExW(folder + "\\*", 1, out data, 0, IntPtr.Zero, 2);
        if (handle == new IntPtr(-1)) return 0;
        do
        {
            if ((data.Attributes & Link) != 0) continue;
            if ((data.Attributes & Directory) == 0) total += ((long)data.SizeHigh << 32) + data.SizeLow;
            else if (data.Name != "." && data.Name != "..") inner.Add(folder + "\\" + data.Name);
        } while (FindNextFileW(handle, out data));
        FindClose(handle);
        return total;
    }

    static long Measure(string root)
    {
        long total = 0;
        var level = new List<string> { root };
        while (level.Count > 0)
        {
            var next = new List<string>();
            Parallel.ForEach(level, new ParallelOptions { MaxDegreeOfParallelism = 8 }, () => new List<string>(), (folder, state, mine) =>
            {
                Interlocked.Add(ref total, Files(folder, mine));
                return mine;
            }, mine => { lock (next) next.AddRange(mine); });
            level = next;
        }
        return total;
    }

    static void Main()
    {
        var input = new StreamReader(Console.OpenStandardInput(), new UTF8Encoding(false));
        var roots = new List<string>();
        for (string line; (line = input.ReadLine()) != null;) if (line.Length > 0) roots.Add(line);
        for (int i = 0; i < roots.Count; i++)
        {
            string path = roots[i].TrimEnd('\\');
            Console.WriteLine(i + "\t" + Measure(path.StartsWith("\\\\") ? path : "\\\\?\\" + path));
            Console.Out.Flush();
        }
    }
}
