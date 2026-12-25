const presenta = { anonimo: false };
const SIN_DIRECCION = new Set(['parecida', 'comparte']);
const CLASES = {
  wiki: { nombre: 'Enlace [[…]]', ancho: 2.4, alfa: 0.75 },
  mencion: { nombre: 'Mención', ancho: 0.7, alfa: 0.22 },
  aprendida: { nombre: 'Aprendida', ancho: 1.3, alfa: 0.7 },
  parecida: { nombre: 'Parecida', ancho: 1.1, alfa: 0.5 }
};
const grupoPorId = new Map([['g', { nombre: 'Grupo real' }]]);
const nombreTipo = t => t;
/*EXTRAIDO*/
/*EXTRAIDO2*/
const mk = (id, titulo) => ({ id, titulo, ruta: 'C:/real/' + id + '.md', grupo: 'g', tipo: 'project', salientes: [], entrantes: [], problemas: [] });
const n = mk('a', 'Nota secreta');
const otras = Array.from({ length: 20 }, (_, i) => mk('o' + i, 'Otra ' + i));
otras.forEach((o, i) => n.salientes.push({ source: n, target: o, clase: i === 7 ? 'wiki' : 'mencion' }));
n.entrantes.push({ source: otras[0], target: n, clase: 'aprendida', datos: { peso: 0.9 } });
n.entrantes.push({ source: otras[1], target: n, clase: 'parecida' });
n.nombra = { archivos: [{ e: { valor: 'src/uno.py' } }, { e: { valor: 'src/uno.py' } }, { e: { valor: 'src/dos.cs' } }] };
n.problemas.push({ tono: 'aviso', texto: 'Enlace roto', linea: 4, arreglo: 'corregir el nombre' });
const texto = buildClaudeContext(n);
const lineas = texto.split('\n');
const conexiones = lineas.filter(l => l.startsWith('- ') && l.includes('(`C:/real/o'));
presenta.anonimo = true;
const anonimo = buildClaudeContext(n);
const A = mk('A', 'Con aviso'); A.problemas.push({ tono: 'aviso', texto: 'x' });
const B = mk('B', 'Vecina'); const C = mk('C', 'Lejana'); const D = mk('D', 'Origen sin aviso');
const link = { source: A, target: B, clase: 'wiki' }; A.salientes.push(link); B.entrantes.push(link);
C.salientes = []; C.entrantes = [];
const nodos = [A, B, C, D];
const estado = { clasesOn: new Set(['wiki']), local: null, seleccionado: null };
const baseVisible = () => true;
const porId = new Map(nodos.map(x => [x.id, x]));
const ids = set => Array.from(set).map(x => x.id).sort().join('');
const sinLocal = ids(nodesWithProblemsAndNeighbors());
estado.local = { id: 'D' };
const conLocal = ids(nodesWithProblemsAndNeighbors());
estado.local = null; estado.seleccionado = C;
const conSeleccion = ids(nodesWithProblemsAndNeighbors());
presenta.anonimo = false;
const trozoFence = buildClaudeContext(Object.assign(mk('Z', 'Titulo\n  con   saltos'), { ruta: 'a``b`c.md' })).split('\n').slice(0, 2);
console.log(JSON.stringify({ sinLocal, conLocal, conSeleccion, trozoFence,
  cabeza: lineas.slice(0, 3),
  n: conexiones.length,
  primera: conexiones[0],
  segunda: conexiones[1],
  tercera: conexiones[2],
  archivos: lineas.filter(l => l.startsWith('- `src/')),
  aviso: lineas.filter(l => l.startsWith('- [aviso]')),
  cuenta: lineas.find(l => l.startsWith('### Conexiones')),
  anonimo,
  fugas: /secreta|real/.test(anonimo)
}));
