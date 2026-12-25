const VERTEX_SOURCE = `
attribute vec3 a_position;
attribute vec3 a_normal;
attribute vec3 a_color;
uniform vec3 u_eye;
uniform vec3 u_right;
uniform vec3 u_up;
uniform vec3 u_forward;
uniform vec3 u_offset;
uniform vec2 u_rotation;
uniform vec2 u_projection;
uniform vec2 u_depth;
uniform vec3 u_tint;
varying vec3 v_color;

vec3 rotate(vec3 value) {
  return vec3(value.x * u_rotation.x - value.y * u_rotation.y,
              value.x * u_rotation.y + value.y * u_rotation.x, value.z);
}

void main() {
  vec3 point = rotate(a_position) + u_offset - u_eye;
  float distance = dot(point, u_forward);
  gl_Position = vec4(dot(point, u_right) * u_projection.x, dot(point, u_up) * u_projection.y,
                     distance * u_depth.x + u_depth.y, distance);
  vec3 normal = normalize(rotate(a_normal));
  float shade = 0.74 + 0.26 * max(0.0, dot(normal, normalize(vec3(-0.49, 0.35, 0.80))));
  v_color = a_color * u_tint * shade;
}`

const FRAGMENT_SOURCE = `
precision mediump float;
varying vec3 v_color;
void main() { gl_FragColor = vec4(v_color, 1.0); }
`

const FACES = [
  [[0, 3, 2, 1], [0, 0, -1]], [[0, 1, 5, 4], [0, -1, 0]],
  [[1, 2, 6, 5], [1, 0, 0]], [[2, 3, 7, 6], [0, 1, 0]],
  [[3, 0, 4, 7], [-1, 0, 0]], [[4, 5, 6, 7], [0, 0, 1]],
]
const WHITE = [1, 1, 1]
const radians = degrees => degrees * Math.PI / 180
const rgb = color => [(color >> 16 & 255) / 255, (color >> 8 & 255) / 255, (color & 255) / 255]

function boxMesh(boxes, door) {
  const vertices = []
  const indices = []
  for (const box of boxes) {
    if (box.door !== door) continue
    const [x, y, z] = box.position
    const [w, d, h] = box.size
    const corners = [[x, y, z], [x + w, y, z], [x + w, y + d, z], [x, y + d, z],
      [x, y, z + h], [x + w, y, z + h], [x + w, y + d, z + h], [x, y + d, z + h]]
    for (const [cornersOnFace, normal] of FACES) {
      const color = rgb(normal[2] === 0 ? box.sideColor : box.topColor)
      const offset = vertices.length / 9
      for (const corner of cornersOnFace) vertices.push(...corners[corner], ...normal, ...color)
      indices.push(offset, offset + 1, offset + 2, offset, offset + 2, offset + 3)
    }
  }
  return {vertices, indices}
}

function residentMesh(parts, shirt) {
  const vertices = []
  const indices = []
  for (const part of parts) {
    if (part.shirt !== shirt) continue
    const offset = vertices.length / 9
    for (let i = 0; i < part.vertices.length; i += 6) {
      vertices.push(...part.vertices.slice(i, i + 6), ...(shirt ? WHITE : part.color))
    }
    for (const index of part.indices) indices.push(offset + index)
  }
  return {vertices, indices}
}

function createProgram(gl) {
  const program = gl.createProgram()
  for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX_SOURCE], [gl.FRAGMENT_SHADER, FRAGMENT_SOURCE]]) {
    const shader = gl.createShader(type)
    gl.shaderSource(shader, source)
    gl.compileShader(shader)
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      const message = gl.getShaderInfoLog(shader)
      gl.deleteShader(shader)
      gl.deleteProgram(program)
      throw new Error(message)
    }
    gl.attachShader(program, shader)
    gl.deleteShader(shader)
  }
  gl.linkProgram(program)
  if (gl.getProgramParameter(program, gl.LINK_STATUS)) return program
  const message = gl.getProgramInfoLog(program)
  gl.deleteProgram(program)
  throw new Error(message)
}

function createCabinRenderer(gl, scene) {
  const program = createProgram(gl)
  const attributes = ['a_position', 'a_normal', 'a_color'].map(name => gl.getAttribLocation(program, name))
  const uniforms = {}
  for (const name of ['eye', 'right', 'up', 'forward', 'offset', 'rotation', 'projection', 'depth', 'tint']) {
    uniforms[name] = gl.getUniformLocation(program, 'u_' + name)
  }
  const buffers = []
  function upload(mesh) {
    const vertices = gl.createBuffer()
    const indices = gl.createBuffer()
    buffers.push(vertices, indices)
    gl.bindBuffer(gl.ARRAY_BUFFER, vertices)
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(mesh.vertices), gl.STATIC_DRAW)
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, indices)
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(mesh.indices), gl.STATIC_DRAW)
    return {vertices, indices, count: mesh.indices.length}
  }

  const body = upload(residentMesh(scene.figure, false))
  const shirt = upload(residentMesh(scene.figure, true))
  const cabins = {}
  for (const id of Object.keys(scene.cabins)) {
    const cabin = scene.cabins[id]
    cabins[id] = {...cabin, shell: upload(boxMesh(cabin.boxes, false)), doors: upload(boxMesh(cabin.boxes, true))}
  }

  function drawMesh(mesh, x, y, z, angle, tint) {
    gl.uniform3f(uniforms.offset, x, y, z)
    gl.uniform2f(uniforms.rotation, Math.cos(angle), Math.sin(angle))
    gl.uniform3fv(uniforms.tint, tint)
    gl.bindBuffer(gl.ARRAY_BUFFER, mesh.vertices)
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, mesh.indices)
    attributes.forEach((attribute, index) => gl.vertexAttribPointer(attribute, 3, gl.FLOAT, false, 36, 12 * index))
    gl.drawElements(gl.TRIANGLES, mesh.count, gl.UNSIGNED_SHORT, 0)
  }

  return {
    draw(id, frame) {
      const cabin = cabins[id]
      if (!cabin || !frame) return
      const width = gl.drawingBufferWidth
      const height = gl.drawingBufferHeight
      if (!width || !height) return
      gl.viewport(0, 0, width, height)
      gl.clearColor(0.949, 0.941, 0.914, 1)
      gl.enable(gl.DEPTH_TEST)
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT)
      gl.useProgram(program)
      attributes.forEach(attribute => gl.enableVertexAttribArray(attribute))
      const [pitch, yaw] = cabin.angles.map(radians)
      const cp = Math.cos(pitch), sp = Math.sin(pitch)
      const cy = Math.cos(yaw), sy = Math.sin(yaw)
      const zoom = 1 / Math.tan(radians(23))
      const near = 2, far = cabin.far
      gl.uniform3fv(uniforms.eye, cabin.eye)
      gl.uniform3f(uniforms.right, -sy, cy, 0)
      gl.uniform3f(uniforms.up, sp * cy, sp * sy, cp)
      gl.uniform3f(uniforms.forward, cp * cy, cp * sy, -sp)
      gl.uniform2f(uniforms.projection, zoom * height / width, zoom)
      gl.uniform2f(uniforms.depth, (far + near) / (far - near), -2 * far * near / (far - near))
      drawMesh(cabin.shell, 0, 0, 0, 0, WHITE)
      if (!frame.doorOpen) drawMesh(cabin.doors, 0, 0, 0, 0, WHITE)
      for (const [x, y, angle, color] of frame.people) {
        drawMesh(body, x, y, 0.3, angle, WHITE)
        drawMesh(shirt, x, y, 0.3, angle, rgb(color))
      }
    },
    dispose() {
      for (const buffer of buffers) gl.deleteBuffer(buffer)
      gl.deleteProgram(program)
    },
  }
}

module.exports = {createCabinRenderer}
