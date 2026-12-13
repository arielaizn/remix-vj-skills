import Metal
import Foundation
let dev=MTLCreateSystemDefaultDevice()!
let queue=dev.makeCommandQueue()!
let args=CommandLine.arguments
let w=Int(args[1])!, h=Int(args[2])!
let lib=try dev.makeLibrary(source:String(contentsOfFile:"world.metal",encoding:.utf8),options:nil)
let pipe=try dev.makeComputePipelineState(function:lib.makeFunction(name:"world")!)
let count=w*h*4
let frames=try Data(contentsOf:URL(fileURLWithPath:args[3]))
let std=FileHandle.standardOutput
let n=4
let pages=(0..<n).map{ _ in dev.makeBuffer(length:count, options:.storageModeShared)! }
var tasks=[MTLCommandBuffer?](repeating:nil,count:n)
let bytes=16*4
let num=frames.count/bytes
let start=Date()
for i in 0..<(num+n){
 autoreleasepool {
 let j=i%n
 let dst=pages[j]
 if let last=tasks[j] {
 last.waitUntilCompleted()
 if last.status == .error {fatalError(last.error!.localizedDescription)}
 std.write(Data(bytesNoCopy:dst.contents(),count:count,deallocator:.none))
 }
 if i>=num {return}
 let command=queue.makeCommandBuffer()!
 let en=command.makeComputeCommandEncoder()!
 en.setComputePipelineState(pipe)
 en.setBuffer(dst,offset:0,index:0)
 frames.withUnsafeBytes { c in en.setBytes(c.baseAddress!.advanced(by:i*bytes),length:bytes,index:1) }
 en.dispatchThreads(MTLSize(width:w,height:h,depth:1),threadsPerThreadgroup:MTLSize(width:16,height:16,depth:1))
 en.endEncoding()
 command.commit()
 tasks[j]=command
 if (i+1)%120==0 || i==num-1 {FileHandle.standardError.write(("\(i+1)/\(num), \(Date().timeIntervalSince(start))s\n").data(using:.utf8)!)}
 }
}
