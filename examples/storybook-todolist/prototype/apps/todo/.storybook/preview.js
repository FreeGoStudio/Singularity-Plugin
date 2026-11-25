import {withAnnotations} from '../../../packages/prototype-annotations/storybook-preview.mjs';
import {PrototypeDocs} from '../../../packages/prototype-annotations/storybook-docs.mjs';
import index from '../../../.manifests/prototype-documentation.json';
export default {tags:['autodocs'],decorators:[withAnnotations],parameters:{prototypeDocumentation:{index,pageId:'todo:/tasks',requirementId:'req1',target:'todo'},docs:{page:PrototypeDocs}}};
