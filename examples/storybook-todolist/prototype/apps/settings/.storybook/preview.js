import {withAnnotations} from '../../../packages/prototype-annotations/storybook-preview.mjs';
import {PrototypeDocs} from '../../../packages/prototype-annotations/storybook-docs.mjs';
import index from '../../../.manifests/prototype-documentation.json';
export default {tags:['autodocs'],decorators:[withAnnotations],parameters:{prototypeDocumentation:{index,pageId:'settings:/settings',requirementId:'req1',target:'settings'},docs:{page:PrototypeDocs}}};
